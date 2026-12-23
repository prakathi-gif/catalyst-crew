"""Run A: deterministic, rule-based extraction (no AI).

It covers the fields that can be read reliably with patterns: header facts,
plan type, vendor deferral, prior authorisation, code sets, and the numeric
bariatric thresholds. Every value carries the exact text it came from.
"""
from __future__ import annotations

import re
import sqlite3

from .records import Extraction, FieldValue

EXTRACTOR = "rules-v1"

CPT = re.compile(r"(?<![\w.])(\d{4}[0-9TFU])(?![\w.])")
HCPCS = re.compile(r"(?<![\w.])([A-CEGHJ-MP-V]\d{4})(?![\w.])")
ICD = re.compile(r"(?<![\w.])([A-TV-Z]\d[0-9A-Z]\.[0-9A-Z]{1,4}|[A-TV-Z]\d{2})(?![\w.])")
CODE_START = re.compile(r"^\s*(Applicable Codes|Coding Information|Applicable CPT / HCPCS / ICD-10 Codes)\s*$", re.M)
CODE_END = re.compile(r"^\s*(Description of Services|Background|Background and Supporting Information|"
                      r"Benefit Considerations|Clinical Evidence|General Background)\s*$", re.M)


def _flat(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _context(text: str, start: int, end: int, before: int = 40, after: int = 60) -> str:
    """A short exact quote around a match, cut at word boundaries."""
    a = max(0, start - before)
    b = min(len(text), end + after)
    q = text[a:b]
    if a > 0 and " " in q:
        q = q[q.index(" ") + 1:]
    if b < len(text) and " " in q:
        q = q[: q.rindex(" ")]
    return q.strip()


def code_segments(segments: list[tuple[str, str]], kind: str, role: str) -> list[tuple[str, str]]:
    if role == "payment":
        return segments
    if kind == "html":
        return [s for s in segments if "Applicable CPT / HCPCS / ICD-10 Codes" in s[0]]
    if kind != "pdf":
        return []
    out, inside = [], False
    for loc, text in segments:
        if not inside and CODE_START.search(text):
            inside = True
            text = text[CODE_START.search(text).start():]
        if inside:
            end = CODE_END.search(text)
            out.append((loc, text[: end.start()] if end else text))
            if end:
                break
    return out


def extract(source_id: str, sha256: str, version: sqlite3.Row, segments: list[tuple[str, str]],
            kind: str, role: str, topic: str) -> Extraction:
    ex = Extraction(source_id=source_id, sha256=sha256, extractor=EXTRACTOR)
    flat_segs = [(loc, _flat(t)) for loc, t in segments]

    def find(pattern: str, flags=re.I, segs=None):
        for loc, t in (segs or flat_segs):
            m = re.search(pattern, t, flags)
            if m:
                return loc, t, m
        return None

    # Header facts: values come from ingestion; the quote is located here.
    for key, label in (("policy_number", r"(?:Policy Number|Number)\s*:?\s*\.*\s*"),
                       ("effective_date", r"Effective(?: Date)?\s*:?\s*\.*\s*"),
                       ("last_review_date", r"Last Review\s*:?\s*"),
                       ("next_review_date", r"Next Review(?: Date)?\s*:?\s*\.*\s*")):
        val = version[key]
        if not val:
            ex.fields[key] = FieldValue(status="not_stated")
            continue
        hit = find(label + r"[^ ]+(?: \d{1,2},)?(?: \d{4})?")
        if hit:
            loc, t, m = hit
            ex.fields[key] = FieldValue(value=val, status="stated", quote=m.group(0), location=loc)
        else:
            ex.fields[key] = FieldValue(value=val, status="needs_review")

    if version["plan_type"]:
        q = version["plan_type_quote"]
        hit = find(re.escape(_flat(q)[:60])) if q else None
        ex.fields["plan_type"] = FieldValue(value=version["plan_type"], status="stated",
                                            quote=_flat(q)[:200] if q else None,
                                            location=hit[0] if hit else None) if q else FieldValue(
            value=version["plan_type"], status="needs_review")
    else:
        ex.fields["plan_type"] = FieldValue(status="not_stated")

    # Vendor deferral: the policy sends the reader to a vendor tool for criteria.
    vendor = None
    for name, pat in (("InterQual", r"refer to the InterQual"), ("MCG", r"refer to (?:the )?MCG"),
                      ("eviCore", r"eviCore[^.]{0,80}guidelines|guidelines[^.]{0,40}eviCore")):
        hit = find(pat)
        if hit:
            loc, t, m = hit
            vendor = FieldValue(value=name, status="stated", quote=_context(t, m.start(), m.end()), location=loc)
            break
    ex.fields["vendor_deferral"] = vendor or FieldValue(status="not_stated")

    # Prior authorisation stated in THIS document.
    hit = find(r"(prior authori[sz]ation|precertification|pre-certification|preauthori[sz]ation)"
               r"[^.]{0,60}\b(is |are )?required|requires? (prior authori[sz]ation|precertification)")
    if hit:
        loc, t, m = hit
        ex.fields["prior_authorization"] = FieldValue(value="required", status="stated",
                                                      quote=_context(t, m.start(), m.end(), 20, 20), location=loc)
    else:
        ex.fields["prior_authorization"] = FieldValue(status="not_stated")

    # Code sets from the code tables only.
    csegs = code_segments(segments, kind, role)
    proc, diag, locs = [], [], []
    for loc, t in csegs:
        p = list(dict.fromkeys(CPT.findall(t) + HCPCS.findall(t)))
        d = ICD.findall(t)
        if p or d:
            locs.append(loc)
        proc += [c for c in p if c not in proc]
        diag += [c for c in d if c not in diag]
    loc_txt = ", ".join(dict.fromkeys(locs)) if locs else None
    ex.fields["procedure_codes"] = (FieldValue(value=proc, status="stated", quote="code table", location=loc_txt)
                                    if proc else FieldValue(status="not_stated"))
    ex.fields["diagnosis_codes"] = (FieldValue(value=diag, status="stated", quote="code table", location=loc_txt)
                                    if diag else FieldValue(status="not_stated"))

    if topic == "bariatric_surgery" and not source_id.endswith("|Medicare|baseline"):
        _bariatric(ex, flat_segs, find)
    if topic == "pay_telehealth":
        _telehealth(ex, flat_segs)
    return ex


BMI_GE = r"BMI\)?[^.;]{0,25}?(?:≥|>=|greater than or equal to|of ≥)\s*(\d{2}(?:\.\d)?)"


def _bariatric(ex: Extraction, segs, find) -> None:
    hit = find(r"adults?\s*\(?\s*(?:aged|age)?\s*(?:≥\s*)?(\d{2})\s*years")
    if hit:
        loc, t, m = hit
        ex.fields["adult_min_age"] = FieldValue(value=int(m.group(1)), status="stated",
                                                quote=_context(t, m.start(), m.end(), 10, 10), location=loc)
    # first two BMI thresholds after the adult criteria start
    start = find(r"adults?\s*\(?\s*(?:aged|age)?\s*(?:≥\s*)?18")
    if start:
        idx = [i for i, s in enumerate(segs) if s[0] == start[0]][0]
        found = []
        for loc, t in segs[idx: idx + 3]:
            offset = t.lower().find("adult") if loc == start[0] else 0
            for m in re.finditer(BMI_GE + r"|BMI\)?[^.;]{0,25}?(\d{2}(?:\.\d)?)\s*(?:-|\u2013|to)\s*\d{2}\.9", t[offset:], re.I):
                num = m.group(1) or m.group(2)
                before = t[:m.start() + offset]
                op = before.rfind("(")
                if op > before.rfind(")") and not t.startswith("(BMI)", op):
                    # inside parentheses: a separate population threshold (e.g. Asian descent)
                    continue
                found.append((loc, t, m.start() + offset, m.end() + offset, float(num)))
                if len(found) == 2:
                    break
            if len(found) == 2:
                break
        for key, f in zip(("adult_bmi_alone", "adult_bmi_with_comorbidity"), found):
            loc, t, a, b, num = f
            ex.fields[key] = FieldValue(value=int(num) if num.is_integer() else num, status="stated",
                                        quote=t[a:b], location=loc)
    hit = find(r"adolescents?[^.]{0,160}?(proven and medically necessary|considered medically necessary)|\(adolescents\)")
    if hit:
        loc, t, m = hit
        ex.fields["adolescent_coverage"] = FieldValue(value="covered", status="stated",
                                                      quote=_context(t, m.start(), m.end(), 0, 0)[:220], location=loc)


def _telehealth(ex: Extraction, segs) -> None:
    mods, pos, locs = [], [], []
    for loc, t in segs:
        for m in re.finditer(r"modifiers?\s+((?:(?:GT|GQ|FQ|FR|93|95|GO)\b[\s,/and or]*)+)", t, re.I):
            for c in re.findall(r"\b(GT|GQ|FQ|FR|93|95|GO)\b", m.group(1), re.I):
                if c.upper() not in mods:
                    mods.append(c.upper()); locs.append(loc)
        for m in re.finditer(r"(?:POS|place of service)\s*(?:code)?s?\s*\(?(0[2-9]|10)\b(?:\s*(?:or|and|,)\s*(0[2-9]|10)\b)?", t, re.I):
            for c in m.groups():
                if c and c not in pos:
                    pos.append(c); locs.append(loc)
    where = ", ".join(dict.fromkeys(locs)) or None
    ex.fields["telehealth_modifiers"] = (FieldValue(value=mods, status="stated", quote="modifier mentions", location=where)
                                         if mods else FieldValue(status="not_stated"))
    ex.fields["place_of_service_codes"] = (FieldValue(value=pos, status="stated", quote="POS mentions", location=where)
                                           if pos else FieldValue(status="not_stated"))
