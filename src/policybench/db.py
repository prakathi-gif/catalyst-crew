"""SQLite storage: sources, immutable versions, located text segments, runs."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from . import DATA

DEFAULT_DB = DATA / "db" / "policybench.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    source_id   TEXT PRIMARY KEY,          -- topic|payer|role
    topic       TEXT NOT NULL,
    payer       TEXT NOT NULL,
    role        TEXT NOT NULL,             -- policy | future | baseline | payment
    url         TEXT NOT NULL,
    note        TEXT
);
CREATE TABLE IF NOT EXISTS versions (
    version_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id         TEXT NOT NULL REFERENCES sources(source_id),
    sha256            TEXT NOT NULL,
    raw_path          TEXT NOT NULL,
    content_type      TEXT,
    kind              TEXT,
    fetched_at        TEXT NOT NULL,
    http_last_modified TEXT,
    policy_number     TEXT,
    title             TEXT,
    effective_date    TEXT,
    last_review_date  TEXT,
    next_review_date  TEXT,
    plan_type         TEXT,
    plan_type_status  TEXT,
    plan_type_quote   TEXT,
    n_segments        INTEGER,
    first_seen_run    INTEGER,
    last_seen_run     INTEGER,
    is_current        INTEGER NOT NULL DEFAULT 1,
    UNIQUE (source_id, sha256)
);
CREATE TABLE IF NOT EXISTS segments (
    version_id  INTEGER NOT NULL REFERENCES versions(version_id),
    seq         INTEGER NOT NULL,
    loc         TEXT NOT NULL,
    text        TEXT NOT NULL,
    PRIMARY KEY (version_id, seq)
);
CREATE TABLE IF NOT EXISTS runs (
    run_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    n_checked   INTEGER DEFAULT 0,
    n_new       INTEGER DEFAULT 0,
    n_unchanged INTEGER DEFAULT 0,
    n_failed    INTEGER DEFAULT 0,
    n_skipped   INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS run_log (
    run_id     INTEGER NOT NULL REFERENCES runs(run_id),
    source_id  TEXT NOT NULL,
    outcome    TEXT NOT NULL,              -- new | unchanged | failed | skipped
    detail     TEXT
);
CREATE TABLE IF NOT EXISTS refdata (
    name       TEXT NOT NULL,
    version    TEXT NOT NULL,
    sha256     TEXT NOT NULL,
    path       TEXT NOT NULL,
    n_codes    INTEGER NOT NULL,
    loaded_at  TEXT NOT NULL,
    PRIMARY KEY (name, version)
);
"""


def connect(path: Path | str = DEFAULT_DB) -> sqlite3.Connection:
    path = Path(path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con
