"""Version diff between two stored versions of a policy.

The whole document is compared sentence by sentence after page furniture
(page numbers, running headers, table-of-contents leaders) is removed, so
page breaks and line wrapping are not reported as changes. Each sentence
keeps the location (page / section) where it starts.
"""
from __future__ import annotations

import difflib
import re
import sqlite3

from .mask import mask
from .textnorm import norm

MAX_LINE = 220  # keep shown text short
FURNITURE = re.compile(r"^(page \d+ of \d+|medical coverage policy: ?\w+|effective \d{1,2}/\d{1,2}/\d{4})$", re.I)
TOC = re.compile(r"\.{4,}\s*\d+\s*$")
SPLIT = re.compile(r"(?<=[.;:])\s+(?=[A-Z\u2022\u25aa])")


def _sentences(con, version_id):
    rows = con.execute("SELECT loc, text FROM segments WHERE version_id=? ORDER BY seq", (version_id,)).fetchall()
    words, locs = [], []          # word stream with the location of each word
    for r in rows:
        for ln in r["text"].splitlines():
            ln = " ".join(ln.split())
            if not ln or FURNITURE.match(ln) or TOC.search(ln):
                continue
            for w in ln.split(" "):
                words.append(w); locs.append(r["loc"])
    text = " ".join(words)
    out, pos, wi = [], 0, 0
    for sent in SPLIT.split(text):
        n = len(sent.split(" ")) if sent else 0
        if sent.strip():
            out.append((locs[wi] if wi < len(locs) else None, sent.strip()))
        wi += n
    return out


def _squash(lines):
    return re.sub(r"\s+", "", norm(" ".join(lines)))


def diff_versions(con: sqlite3.Connection, old_id: int, new_id: int) -> dict:
    a, b = _sentences(con, old_id), _sentences(con, new_id)
    na, nb = [norm(t) for _, t in a], [norm(t) for _, t in b]
    sm = difflib.SequenceMatcher(a=na, b=nb, autojunk=False)
    changes = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        old, new = [t for _, t in a[i1:i2]], [t for _, t in b[j1:j2]]
        if _squash(old) == _squash(new):
            continue  # only spacing / wrapping differs
        changes.append({
            "op": op,
            "old_location": a[i1][0] if i1 < i2 else None,
            "new_location": b[j1][0] if j1 < j2 else None,
            "old": [mask(t)[:MAX_LINE] for t in old][:8],
            "new": [mask(t)[:MAX_LINE] for t in new][:8],
        })
    meta = {}
    for side, vid in (("old", old_id), ("new", new_id)):
        r = con.execute("SELECT v.*, s.url FROM versions v JOIN sources s USING(source_id) WHERE version_id=?",
                        (vid,)).fetchone()
        meta[side] = {k: r[k] for k in ("source_id", "sha256", "policy_number", "effective_date",
                                        "last_review_date", "next_review_date", "url")}
    return {"meta": meta, "similarity": round(sm.ratio(), 4), "n_changes": len(changes), "changes": changes}
