"""Full pipeline after ingestion: extract (two runs) -> verify -> compare -> diff.

Writes results/*.json. Those files hold only our structured fields, short
quotes, locations and links - never whole policy text - so they can be
committed and the dashboard can run from them without network or API key.
"""
from __future__ import annotations

import datetime as dt
import json
from collections import Counter
from pathlib import Path

from . import ROOT, compare, db, diff, extract_rules, refdata, verify
from .mask import mask_obj
from .llm import get_provider

RESULTS = ROOT / "results"
COMPARED_ROLES = {"policy", "baseline", "baseline_fee", "payment"}


def _segments(con, version_id):
    return [(r["loc"], r["text"]) for r in con.execute(
        "SELECT loc, text FROM segments WHERE version_id=? ORDER BY seq", (version_id,))]


def run(con=None, provider_name: str | None = None, today: dt.date | None = None, out: Path = RESULTS) -> dict:
    con = con or db.connect()
    today = today or dt.date.today()
    z = refdata.find_icd10_zip()
    codes = refdata.CodeChecker(refdata.load_icd10(z) if z else None)
    provider = get_provider(provider_name)

    rows = con.execute("""SELECT v.*, s.topic, s.payer, s.role, s.url FROM versions v
                          JOIN sources s USING(source_id) WHERE v.is_current=1 ORDER BY s.source_id""").fetchall()
    if not rows:
        # protect the saved demo results in a fresh clone
        raise SystemExit("No ingested documents in the local database: run `python -m policybench run` "
                         "(or `ingest`) first. The saved results in results/ were left unchanged.")
    records: dict[str, dict] = {}
    by_topic: dict[str, dict[str, dict]] = {}
    totals, per_run = Counter(), {}
    for r in rows:
        segs = _segments(con, r["version_id"])
        runs = [extract_rules.extract(r["source_id"], r["sha256"], r, segs, r["kind"], r["role"], r["topic"])]
        ai = provider.extract(r["source_id"], r["sha256"], segs)
        if ai:
            runs.append(ai)
        fields, inds, log = verify.verify_and_merge(runs, segs, codes)
        totals.update(log)
        per_run[r["source_id"]] = dict(log)
        rec = {"source_id": r["source_id"], "topic": r["topic"], "payer": r["payer"], "role": r["role"],
               "url": r["url"], "sha256": r["sha256"], "kind": r["kind"],
               "extractors": [x.extractor for x in runs], "fields": fields, "indications": inds,
               "citation_log": dict(log)}
        records[r["source_id"]] = rec
        if r["role"] in COMPARED_ROLES:
            side = by_topic.setdefault(r["topic"], {})
            if r["payer"] in side:      # e.g. Medicare telehealth: services rule + fee rule
                side[r["payer"]] = _merge(side[r["payer"]], rec)
            else:
                side[r["payer"]] = rec

    findings = compare.all_findings(by_topic, today)

    diffs = []
    for sid_new, sid_old in _version_pairs(con):
        diffs.append(diff.diff_versions(con, sid_old, sid_new))

    out.mkdir(parents=True, exist_ok=True)
    summary = {"generated": dt.datetime.now().isoformat(timespec="seconds"), "today": today.isoformat(),
               "n_records": len(records), "n_findings": len(findings),
               "n_conflicts": sum(f["kind"] == "conflict" for f in findings),
               "n_gaps": sum(f["kind"] == "gap" for f in findings),
               "n_stale": sum(f["kind"] == "stale" for f in findings),
               "citation_totals": dict(totals), "citation_per_source": per_run,
               "icd10_list": z.parent.name if z else None, "provider": provider.name}
    for name, obj in (("records", records), ("findings", findings), ("diffs", diffs), ("summary", summary)):
        (out / f"{name}.json").write_text(json.dumps(mask_obj(obj), indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    return summary


def _merge(a: dict, b: dict) -> dict:
    """One payer, two documents: a stated value wins over not stated; each value
    keeps the link of the document it came from."""
    out = {**a, "fields": dict(a["fields"]), "indications": a["indications"] + b["indications"]}
    for k, fv in b["fields"].items():
        cur = out["fields"].get(k)
        if fv.get("status") == "stated" and (not cur or cur.get("status") != "stated"):
            out["fields"][k] = {**fv, "source_url": b["url"]}
    return out


def _version_pairs(con):
    """(new_version_id, old_version_id): real earlier versions of the same source,
    plus a published 'future' copy against the current policy."""
    pairs = []
    for r in con.execute("""SELECT source_id FROM versions GROUP BY source_id HAVING COUNT(*) > 1"""):
        vs = con.execute("SELECT version_id FROM versions WHERE source_id=? ORDER BY version_id", (r[0],)).fetchall()
        pairs.append((vs[-1][0], vs[-2][0]))
    for f in con.execute("""SELECT v.version_id, s.topic, s.payer FROM versions v JOIN sources s USING(source_id)
                            WHERE s.role='future' AND v.is_current=1""").fetchall():
        cur = con.execute("""SELECT v.version_id FROM versions v JOIN sources s USING(source_id)
                             WHERE s.topic=? AND s.payer=? AND s.role='policy' AND v.is_current=1""",
                          (f["topic"], f["payer"])).fetchone()
        if cur:
            pairs.append((f["version_id"], cur[0]))
    # officially published earlier versions (e.g. Medicare NCD version N-1) against the current one
    for p in con.execute("""SELECT v.version_id, s.topic, s.payer FROM versions v JOIN sources s USING(source_id)
                            WHERE s.role='previous' AND v.is_current=1""").fetchall():
        cur = con.execute("""SELECT v.version_id FROM versions v JOIN sources s USING(source_id)
                             WHERE s.topic=? AND s.payer=? AND s.role IN ('baseline','policy') AND v.is_current=1""",
                          (p["topic"], p["payer"])).fetchone()
        if cur:
            pairs.append((cur[0], p["version_id"]))
    return pairs
