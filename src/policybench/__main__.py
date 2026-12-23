"""Command line.

    python -m policybench ingest [--refresh] [--topic TOPIC]
    python -m policybench refdata
    python -m policybench status
"""
from __future__ import annotations

import argparse
import sys

from . import config, db, ingest, refdata
from .fetch import Fetcher


def cmd_ingest(args) -> int:
    con = db.connect()
    res = ingest.run(con, Fetcher(), config.load(), refresh=args.refresh, only_topic=args.topic)
    print(f"\nrun {res['run_id']}: new={res['new']} unchanged={res['unchanged']} "
          f"failed={res['failed']} skipped={res['skipped']}")
    return 1 if res["failed"] else 0


def cmd_refdata(args) -> int:
    con = db.connect()
    z = refdata.find_icd10_zip()
    if not z:
        print("ICD-10-CM zip not found under data/refdata/icd10cm/<version>/ - code checks will be format-only")
        return 0
    codes = refdata.load_icd10(z)
    refdata.register(con, "icd10cm", z.parent.name, z, len(codes))
    print(f"ICD-10-CM {z.parent.name}: {len(codes)} codes from {z.name}")
    print("HCPCS Level II: format + presence check (no reachable official list)")
    print("NCCI PTP/MUE: not available (cms.gov blocked on our network)")
    return 0


def cmd_status(args) -> int:
    con = db.connect()
    rows = con.execute(
        """SELECT s.source_id, v.policy_number, v.effective_date, v.last_review_date, v.next_review_date,
                  v.plan_type, v.plan_type_status, v.n_segments,
                  (SELECT COUNT(*) FROM versions v2 WHERE v2.source_id=s.source_id) AS n_versions
           FROM sources s LEFT JOIN versions v ON v.source_id=s.source_id AND v.is_current=1
           ORDER BY s.source_id""").fetchall()
    for r in rows:
        print(f"{r['source_id'][:58]:58} {str(r['policy_number']):14} eff={r['effective_date']} "
              f"last={r['last_review_date']} next={r['next_review_date']} plan={r['plan_type']}"
              f"({r['plan_type_status']}) segs={r['n_segments']} versions={r['n_versions']}")
    for r in con.execute("SELECT * FROM runs ORDER BY run_id DESC LIMIT 3"):
        print(dict(r))
    return 0


def cmd_analyse(args) -> int:
    from . import pipeline
    s = pipeline.run(provider_name=args.provider)
    print(f"records={s['n_records']} findings={s['n_findings']} (conflicts={s['n_conflicts']} "
          f"gaps={s['n_gaps']} stale={s['n_stale']})")
    print("citation check:", s["citation_totals"])
    return 0


def cmd_all(args) -> int:
    rc = cmd_ingest(args)
    cmd_refdata(args)
    return cmd_analyse(args) or rc


def cmd_evaluate(args) -> int:
    from . import evaluate
    res = evaluate.run(holdout=args.holdout, single_labeler=args.single_labeler)
    print("agreement:", res["agreement"])
    for r in res["per_field"]:
        print(r)
    return 0


def cmd_labelkit(args) -> int:
    from . import labelkit
    for name in args.labelers:
        print("created", labelkit.build(name))
    return 0


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="policybench")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("ingest", help="fetch and version all configured sources")
    i.add_argument("--refresh", action="store_true", help="re-check each URL (conditional request) instead of using the cache")
    i.add_argument("--topic")
    i.set_defaults(func=cmd_ingest)
    sub.add_parser("refdata", help="load and version reference code lists").set_defaults(func=cmd_refdata)
    sub.add_parser("status", help="show the latest version of every source").set_defaults(func=cmd_status)
    sub.add_parser("reparse", help="re-run parsing on stored files (no network)").set_defaults(
        func=lambda a: (ingest.reparse_all(db.connect(), config.load()), 0)[1])
    an = sub.add_parser("analyse", help="extract, check citations, compare, diff (no network)")
    an.add_argument("--provider", help="cached (default) or ollama")
    an.set_defaults(func=cmd_analyse)
    al = sub.add_parser("run", help="full pipeline: ingest + refdata + analyse")
    al.add_argument("--refresh", action="store_true")
    al.add_argument("--topic")
    al.add_argument("--provider")
    al.set_defaults(func=cmd_all)
    ev = sub.add_parser("evaluate", help="score extraction against the team's hand labels")
    ev.add_argument("--holdout", action="store_true", help="score the held-out set (allowed once)")
    ev.add_argument("--single-labeler", action="store_true",
                    help="allow scoring with one labeler (no agreement measured; disclosed in the output)")
    ev.set_defaults(func=cmd_evaluate)
    lf = sub.add_parser("labelform", help="create blank plain-text labeling forms (Notepad)")
    lf.add_argument("labelers", nargs="*", default=["labeler_1", "labeler_2"])
    lf.add_argument("--policies", nargs="+", default=["V1", "V2"])
    lf.set_defaults(func=lambda a: [print("created", __import__("policybench.labelform", fromlist=["x"]).build(n, a.policies)) for n in a.labelers] and 0)
    lk = sub.add_parser("labelkit", help="create blank labeling workbooks")
    lk.add_argument("labelers", nargs="*", default=["labeler_1", "labeler_2"])
    lk.set_defaults(func=cmd_labelkit)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
