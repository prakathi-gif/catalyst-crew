"""Ingestion with versioning.

For each configured source: fetch politely, fingerprint the bytes (SHA-256),
and only if this source has never had these bytes before, parse it, extract
header facts and plan type, and store a new immutable version. Unchanged
files are recorded as "unchanged" and not re-parsed.
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import time
from pathlib import Path

from . import DATA, config as cfg, meta, parse, plan_type
from .fetch import BlockedError, Fetcher, FetchResult

RAW = DATA / "raw"


def _slug(source_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", source_id).strip("_")


def _ext(kind: str) -> str:
    return {"pdf": ".pdf", "html": ".html", "ncd_json": ".json"}[kind]


def analyse(content_type: str, body: bytes, src: cfg.Source):
    doc = parse.parse(content_type, body, src.url)
    if doc.kind == "ncd_json":
        hdr = meta.extract_ncd_header(body)
    else:
        hdr = meta.extract_header(doc.header_text, src.url)
    pt = plan_type.classify(doc.header_text, src.url, src.payer)
    return doc, hdr, pt


def reparse_all(con: sqlite3.Connection, conf: cfg.Config, log=print) -> int:
    """Re-run parsing and header extraction on stored files (no network).
    Used when the parser improves; versions and fingerprints stay the same."""
    by_id = {s.source_id: s for s in conf.sources}
    n = 0
    for v in con.execute("SELECT version_id, source_id, raw_path, content_type FROM versions").fetchall():
        src = by_id.get(v["source_id"])
        if src is None:
            continue
        body = Path(v["raw_path"]).read_bytes()
        doc, hdr, pt = analyse(v["content_type"], body, src)
        con.execute(
            """UPDATE versions SET policy_number=?, title=?, effective_date=?, last_review_date=?,
               next_review_date=?, plan_type=?, plan_type_status=?, plan_type_quote=?, n_segments=?
               WHERE version_id=?""",
            (hdr.policy_number, hdr.title, hdr.effective_date, hdr.last_review_date, hdr.next_review_date,
             pt.value, pt.status, pt.quote, len(doc.segments), v["version_id"]))
        con.execute("DELETE FROM segments WHERE version_id=?", (v["version_id"],))
        con.executemany("INSERT INTO segments(version_id, seq, loc, text) VALUES (?,?,?,?)",
                        [(v["version_id"], i, s.loc, s.text) for i, s in enumerate(doc.segments)])
        n += 1
    con.commit()
    log(f"re-parsed {n} stored versions")
    return n


MANUAL = DATA / "manual"


class ManualMissing(Exception):
    """A hand-saved copy has not been provided yet."""


def read_manual(src: cfg.Source, manual_dir: Path | None = None) -> FetchResult:
    """Read a page the team saved by hand. It is accepted only if it names its own
    official address (e.g. the canonical link), so a wrong file cannot slip in."""
    path = (manual_dir or MANUAL) / src.manual_file
    if not path.exists():
        raise ManualMissing(f"waiting for a hand-saved copy at data/manual/{src.manual_file}")
    body = path.read_bytes()
    if src.url.encode() not in body:
        raise ValueError(f"{path.name} does not contain its official address {src.url}; not accepted")
    ctype = "application/pdf" if body[:4] == b"%PDF" else "text/html; charset=utf-8"
    fetched = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(path.stat().st_mtime))
    return FetchResult(url=src.url, final_url=src.url, status=200, content_type=ctype, body=body,
                       sha256=hashlib.sha256(body).hexdigest(), fetched_at=fetched,
                       last_modified=None, etag=None, from_cache=False)


def ingest_source(con: sqlite3.Connection, fetcher: Fetcher, src: cfg.Source, run_id: int,
                  refresh: bool = False, raw_dir: Path = RAW) -> str:
    con.execute(
        "INSERT INTO sources(source_id, topic, payer, role, url, note) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(source_id) DO UPDATE SET url=excluded.url, note=excluded.note",
        (src.source_id, src.topic, src.payer, src.role, src.url, src.note),
    )
    res = read_manual(src) if src.manual_file else fetcher.get(src.url, refresh=refresh)
    if res.status != 200 or not res.body:
        raise RuntimeError(f"HTTP {res.status} for {src.url} (final {res.final_url})")
    row = con.execute("SELECT version_id FROM versions WHERE source_id=? AND sha256=?",
                      (src.source_id, res.sha256)).fetchone()
    if row:
        con.execute("UPDATE versions SET last_seen_run=? WHERE version_id=?", (run_id, row["version_id"]))
        return "unchanged"

    doc, hdr, pt = analyse(res.content_type, res.body, src)

    raw_path = raw_dir / _slug(src.source_id) / f"{res.sha256[:16]}{_ext(doc.kind)}"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_bytes(res.body)

    con.execute("UPDATE versions SET is_current=0 WHERE source_id=?", (src.source_id,))
    cur = con.execute(
        """INSERT INTO versions(source_id, sha256, raw_path, content_type, kind, fetched_at,
           http_last_modified, policy_number, title, effective_date, last_review_date,
           next_review_date, plan_type, plan_type_status, plan_type_quote, n_segments,
           first_seen_run, last_seen_run, is_current)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)""",
        (src.source_id, res.sha256, str(raw_path), res.content_type, doc.kind, res.fetched_at,
         res.last_modified, hdr.policy_number, hdr.title, hdr.effective_date, hdr.last_review_date,
         hdr.next_review_date, pt.value, pt.status, pt.quote, len(doc.segments), run_id, run_id),
    )
    vid = cur.lastrowid
    con.executemany("INSERT INTO segments(version_id, seq, loc, text) VALUES (?,?,?,?)",
                    [(vid, i, s.loc, s.text) for i, s in enumerate(doc.segments)])
    return "new"


def run(con: sqlite3.Connection, fetcher: Fetcher, conf: cfg.Config, refresh: bool = False,
        only_topic: str | None = None, raw_dir: Path = RAW, log=print) -> dict:
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    run_id = con.execute("INSERT INTO runs(started_at) VALUES (?)", (started,)).lastrowid
    counts = {"new": 0, "unchanged": 0, "failed": 0, "skipped": 0}
    for src in conf.sources:
        if only_topic and src.topic != only_topic:
            continue
        try:
            outcome, detail = ingest_source(con, fetcher, src, run_id, refresh, raw_dir), None
        except BlockedError as e:
            outcome, detail = "skipped", f"blocked: {e}"
        except ManualMissing as e:
            outcome, detail = "skipped", str(e)
        except Exception as e:  # noqa: BLE001 - recorded per source, run continues
            outcome, detail = "failed", f"{type(e).__name__}: {e}"
        counts[outcome] += 1
        con.execute("INSERT INTO run_log(run_id, source_id, outcome, detail) VALUES (?,?,?,?)",
                    (run_id, src.source_id, outcome, detail))
        con.commit()
        log(f"{outcome:9} {src.source_id}" + (f"  ({detail})" if detail else ""))
    n_checked = sum(counts.values())
    for gated in conf.license_gated:
        if only_topic and gated["topic"] != only_topic:
            continue
        counts["skipped"] += 1
        log(f"{'skipped':9} {gated['topic']}|Medicare|baseline  ({gated['document']}: needs CMS license acceptance)")
    con.execute(
        "UPDATE runs SET finished_at=?, n_checked=?, n_new=?, n_unchanged=?, n_failed=?, n_skipped=? WHERE run_id=?",
        (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), n_checked,
         counts["new"], counts["unchanged"], counts["failed"], counts["skipped"], run_id),
    )
    con.commit()
    return {"run_id": run_id, **counts}
