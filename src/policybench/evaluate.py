"""Score extraction against the team's hand labels.

  python -m policybench evaluate             # tuning set only
  python -m policybench evaluate --holdout   # held-out set, allowed ONCE

Gold answer per row: where both labelers agree, that answer. Where they
disagree, the row is settled in validation/labels/final.xlsx (same layout,
filled together by both labelers); rows still unsettled are excluded and
counted. Codes are scored as sets (precision / recall over codes); fixed
fields by exact match after light normalisation. Nothing here creates labels.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import tomllib
from pathlib import Path

from openpyxl import load_workbook

from . import ROOT

VAL = ROOT / "validation"
LABELS = VAL / "labels"
RESULTS = ROOT / "results"
SCORED_FIELDS = ["policy_number", "effective_date", "plan_type", "procedure_codes", "prior_authorization",
                 "vendor_deferral"]
SET_FIELDS = {"procedure_codes"}
HOLDOUT_MARK = RESULTS / "holdout_scored.json"


def read_workbook(path: Path) -> dict[str, dict[str, dict]]:
    """{policy_id: {field: {"answer":..., "status":...}}} for rows that were filled in."""
    wb = load_workbook(path, data_only=True)
    out = {}
    for ws in wb.worksheets:
        hdr = next((r for r in range(1, 40) if ws.cell(r, 1).value == "field"), None)
        if not hdr:
            continue
        rows = {}
        for r in range(hdr + 1, ws.max_row + 1):
            key = ws.cell(r, 1).value
            ans, status = ws.cell(r, 4).value, ws.cell(r, 5).value
            if key and (ans not in (None, "") or status not in (None, "")):
                rows[str(key).strip()] = {"answer": ans, "status": (str(status).strip().lower() if status else None)}
        if rows:
            out[ws.title] = rows
    return out


def _date(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.strftime("%Y-%m-%d")
    from .meta import to_iso
    return to_iso(str(v).strip()) or str(v).strip()


def canon(field: str, label: dict):
    """Turn a label row into a comparable value; None means 'not stated'."""
    status, ans = label.get("status"), label.get("answer")
    if status == "not_stated" or ans in (None, ""):
        return None
    if field in SET_FIELDS:
        return frozenset(c.upper() for c in re.findall(r"\b[0-9A-Z]\d{3}[0-9A-Z]\b", str(ans).upper()))
    if field == "effective_date":
        return _date(ans)
    s = str(ans).strip().lower()
    if field == "vendor_deferral" and s in ("none", "no", "not_stated"):
        return None
    return s


def canon_pred(field: str, fv: dict | None):
    if not fv or fv.get("status") == "not_stated" or fv.get("value") in (None, [], ""):
        return None
    v = fv["value"]
    if field in SET_FIELDS:
        return frozenset(str(c).upper() for c in v)
    return str(v).strip().lower()


def gold_labels(labelers: dict[str, dict], final: dict | None):
    names = sorted(labelers)
    gold, agree, total, unresolved = {}, 0, 0, []
    pids = set().union(*[set(v) for v in labelers.values()]) if labelers else set()
    for pid in pids:
        for field in SCORED_FIELDS:
            vals = [canon(field, labelers[n].get(pid, {}).get(field, {})) if field in labelers[n].get(pid, {})
                    else "MISSING" for n in names]
            if "MISSING" in vals:
                continue
            total += 1
            if len(set(map(repr, vals))) == 1:
                agree += 1
                gold[(pid, field)] = vals[0]
            elif final and field in final.get(pid, {}):
                gold[(pid, field)] = canon(field, final[pid][field])
            else:
                unresolved.append(f"{pid}.{field}")
    return gold, {"rows_labeled_by_both": total, "rows_agreed": agree,
                  "percent_agreement": round(100 * agree / total, 1) if total else None,
                  "unresolved": unresolved}


def score(gold: dict, records: dict, policies: list[dict]) -> list[dict]:
    by_id = {p["id"]: p for p in policies}
    per = {f: {"tp": 0, "fp": 0, "fn": 0, "n": 0} for f in SCORED_FIELDS}
    for (pid, field), g in gold.items():
        rec = records.get(by_id[pid]["source_id"]) if pid in by_id else None
        if not rec:
            continue
        p = canon_pred(field, rec["fields"].get(field))
        c = per[field]
        c["n"] += 1
        if field in SET_FIELDS:
            g, p = g or frozenset(), p or frozenset()
            c["tp"] += len(g & p); c["fp"] += len(p - g); c["fn"] += len(g - p)
        elif p is not None and g is not None and p == g:
            c["tp"] += 1
        else:
            c["fp"] += p is not None
            c["fn"] += g is not None
    out = []
    for f, c in per.items():
        prec = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else None
        rec_ = c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else None
        out.append({"field": f, "rows": c["n"], "tp": c["tp"], "fp": c["fp"], "fn": c["fn"],
                    "precision": None if prec is None else round(prec, 3),
                    "recall": None if rec_ is None else round(rec_, 3)})
    return out


def run(holdout: bool = False, single_labeler: bool = False) -> dict:
    policies = tomllib.loads((VAL / "policies.toml").read_text(encoding="utf-8"))["policy"]
    split = "holdout" if holdout else "tune"
    if holdout and HOLDOUT_MARK.exists():
        raise SystemExit(f"The held-out test was already run ({HOLDOUT_MARK.name}). It is run once only.")
    ids = {p["id"] for p in policies if p["split"] == split}
    from . import labelform
    labelers = {}
    for x in sorted(LABELS.glob("labeler_*.xlsx")):
        rows = {pid: v for pid, v in read_workbook(x).items() if pid in ids}
        if rows:
            labelers[x.stem] = rows
    # plain-text forms (Notepad) are an alternative to the workbook; a form answer
    # fills a row the same labeler left empty in the workbook
    for x in sorted(LABELS.glob("labeler_*_form.txt")):
        name = x.stem.removesuffix("_form")
        for pid, rows in labelform.parse(x).items():
            if pid in ids:
                for k, v in rows.items():
                    labelers.setdefault(name, {}).setdefault(pid, {}).setdefault(k, v)
    labelers = {n: v for n, v in labelers.items() if v}
    need = 1 if single_labeler else 2
    if len(labelers) < need:
        raise SystemExit(f"Need two filled labeler workbooks for the {split} set; found {len(labelers)}.")
    final_p = LABELS / "final.xlsx"
    final = read_workbook(final_p) if final_p.exists() else None
    gold, agreement = gold_labels(labelers, final)
    if len(labelers) == 1:
        # one person cannot agree with themselves: say so instead of reporting 100%
        agreement = {"rows_labeled_by_both": 0, "rows_agreed": 0, "percent_agreement": None,
                     "unresolved": [], "single_labeler": True}
    records = json.loads((RESULTS / "records.json").read_text(encoding="utf-8"))
    res = {"split": split, "policies": sorted(ids), "labelers": sorted(labelers),
           "scored_at": dt.datetime.now().isoformat(timespec="seconds"),
           "agreement": agreement, "per_field": score(gold, records, policies),
           "note": f"Scored on the {split} set ({', '.join(sorted(ids))}) against hand labels by "
                   f"{len(labelers)} labeler(s). Small sample: treat as indicative."
                   + (" Single labeler: no second person was available, so no agreement "
                      "between labelers was measured." if len(labelers) == 1 else "")}
    path = RESULTS / ("validation_holdout.json" if holdout else "validation.json")
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    if holdout:
        HOLDOUT_MARK.write_text(json.dumps({"scored_at": res["scored_at"]}), encoding="utf-8")
    return res
