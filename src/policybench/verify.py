"""Citation checker, code checks and computed confidence. Plain code, no AI.

Citation check per stated value:
  accepted   quote found in the segment the extractor named
  corrected  quote found, but in another segment: the location is corrected
  rejected   quote not found anywhere in the document: the fact is not used
             in comparisons and goes to the review queue
"not_stated" needs no quote. Code-list values are checked code by code:
each code must appear in the cited text; codes that do not are removed.

Confidence (0-1) is computed only from:
  quote      1.0 accepted, 0.8 corrected, 0.0 rejected
  codes      share of codes passing format / official-list / presence checks
  agreement  1.0 both runs agree, 0.5 only one run has the field, 0.0 they differ
"""
from __future__ import annotations

from collections import Counter

from .records import Extraction, FieldValue
from .refdata import CodeChecker
from .textnorm import norm

PSEUDO_QUOTES = {"code table", "modifier mentions", "pos mentions"}
WEIGHTS = {"quote": 0.5, "codes": 0.2, "agreement": 0.3}
CODE_FIELDS = {"procedure_codes", "diagnosis_codes", "telehealth_modifiers", "place_of_service_codes"}


class Checker:
    def __init__(self, segments: list[tuple[str, str]], codes: CodeChecker):
        self.segments = [(loc, norm(text)) for loc, text in segments]
        self.raw_all = "\n".join(t for _, t in segments)
        self.codes = codes
        self.log: Counter = Counter()

    def _segs_at(self, location: str | None):
        if not location:
            return []
        want = [norm(x) for x in location.split(",") if x.strip()]
        return [(l, t) for l, t in self.segments if any(w in norm(l) for w in want)]

    def check_quote(self, fv: FieldValue) -> None:
        q = norm(fv.quote or "")
        here = self._segs_at(fv.location)
        if any(q in t for _, t in here):
            fv.check = "accepted"
            return
        for loc, t in self.segments:
            if q and q in t:
                fv.check, fv.location = "corrected", loc
                return
        fv.check = "rejected"

    def code_ok(self, code: str) -> bool:
        c = code.strip()
        present = self.codes.present_in(c, self.raw_all)
        if self.codes.cpt_format_ok(c) or self.codes.hcpcs_format_ok(c):
            return present
        if "." in c or len(c) == 3:
            valid = self.codes.icd10_valid(c)
            if valid is None:
                return present
            # a 3-character category is valid if any billable code starts with it
            return present and (valid or any(x.startswith(c.replace(".", "")) for x in self.codes.icd10 or ()))
        return present  # modifiers / place-of-service: presence only

    def check_field(self, key: str, fv: FieldValue) -> float | None:
        """Returns the code score (or None if not a code field)."""
        if fv.status == "not_stated":
            fv.check = "no_quote_needed"
            self.log["not_stated"] += 1
            return None
        if key in CODE_FIELDS and isinstance(fv.value, list):
            ok = [c for c in fv.value if self.code_ok(c)]
            score = len(ok) / len(fv.value) if fv.value else 1.0
            if not ok:
                fv.check = "rejected"
            elif len(ok) < len(fv.value):
                fv.value, fv.check = ok, "corrected"
            else:
                fv.check = "accepted"
            self.log[fv.check] += 1
            return score
        if not fv.quote and fv.status == "needs_review":
            fv.check = "no_quote"      # value came from metadata, not text: a human must confirm it
        elif not fv.quote:
            fv.check = "rejected"
        else:
            self.check_quote(fv)
        self.log[fv.check] += 1
        return None


def _same(a, b) -> bool:
    def n(v):
        if isinstance(v, list):
            return frozenset(str(x).strip().upper() for x in v)
        try:
            return float(v)
        except (TypeError, ValueError):
            return str(v).strip().lower() if v is not None else None
    return n(a) == n(b)


def confidence(parts: dict[str, float]) -> float:
    tot = sum(WEIGHTS[k] for k in parts)
    return round(sum(WEIGHTS[k] * v for k, v in parts.items()) / tot, 3) if tot else 0.0


def verify_and_merge(runs: list[Extraction], segments, codes: CodeChecker) -> tuple[dict, list[dict], Counter]:
    """Check every run, then merge them into one record per field."""
    chk = Checker(segments, codes)
    code_scores: dict[tuple[int, str], float] = {}
    for i, ex in enumerate(runs):
        for key, fv in ex.fields.items():
            s = chk.check_field(key, fv)
            if s is not None:
                code_scores[(i, key)] = s
        for ind in ex.indications:
            chk.check_field("indication", ind.decision)

    merged: dict[str, dict] = {}
    keys = dict.fromkeys(k for ex in runs for k in ex.fields)
    for key in keys:
        cands = [(i, ex.fields[key]) for i, ex in enumerate(runs) if key in ex.fields]
        usable = [(i, f) for i, f in cands if f.check != "rejected"]
        stated = [(i, f) for i, f in usable if f.status == "stated"]
        if len(cands) == 1:
            agreement = 0.5
        elif len(stated) == 2:
            agreement = 1.0 if _same(stated[0][1].value, stated[1][1].value) else 0.0
        elif len(stated) == 0 and all(f.status == "not_stated" for _, f in usable) and len(usable) == len(cands):
            agreement = 1.0
        else:
            agreement = 0.0 if len(stated) == 1 and len(usable) == 2 else 0.5
        if stated:
            # prefer an accepted quote; AI run is listed last and wins ties on richer quotes
            i, best = sorted(stated, key=lambda x: (x[1].check != "accepted", -x[0]))[0]
        elif usable:
            i, best = usable[0]
        else:
            i, best = cands[0]
        final = best.model_copy(deep=True)
        parts = {"quote": {"accepted": 1.0, "corrected": 0.8, "rejected": 0.0, "no_quote": 0.0}.get(best.check, 1.0),
                 "agreement": agreement}
        if (i, key) in code_scores:
            parts["codes"] = code_scores[(i, key)]
        if agreement == 0.0 and len(stated) == 2:
            final.status = "needs_review"   # the two runs disagree
        if all(f.check == "rejected" for _, f in cands):
            final.status = "needs_review"
        final.confidence_parts = parts
        final.confidence = confidence(parts)
        merged[key] = {**final.model_dump(), "runs": {runs[j].extractor: {"value": f.value, "status": f.status,
                                                                         "check": f.check} for j, f in cands}}
    indications = []
    for ex in runs:
        for ind in ex.indications:
            d = ind.decision
            parts = {"quote": {"accepted": 1.0, "corrected": 0.8, "rejected": 0.0}.get(d.check, 1.0), "agreement": 0.5}
            d.confidence_parts, d.confidence = parts, confidence(parts)
            if d.check == "rejected":
                d.status = "needs_review"
            indications.append({**ind.model_dump(), "extractor": ex.extractor})
    return merged, indications, chk.log
