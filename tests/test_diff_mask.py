"""Version diff and licensed-text masking, on clearly fake data."""
import sqlite3

from policybench import db, diff
from policybench.mask import MASK, mask, mask_obj


def _con():
    con = sqlite3.connect(":memory:"); con.row_factory = sqlite3.Row
    con.executescript(db.SCHEMA)
    con.execute("INSERT INTO sources VALUES ('t|Fake|policy','t','Fake','policy','https://example.invalid/p',NULL)")
    return con


def _version(con, vid, sha, pages):
    con.execute("""INSERT INTO versions (version_id, source_id, sha256, raw_path, fetched_at, effective_date)
                   VALUES (?, 't|Fake|policy', ?, 'x', 'now', '2026-01-01')""", (vid, sha))
    for i, t in enumerate(pages):
        con.execute("INSERT INTO segments VALUES (?,?,?,?)", (vid, i, f"page {i + 1}", t))


def test_diff_ignores_wrapping_and_page_furniture_but_finds_real_change():
    con = _con()
    _version(con, 1, "a", ["Page 1 of 2\nFake rule one applies to adults.\nFake rule two needs a\nprior visit.",
                           "Page 2 of 2\nFake limit is 4 units per day."])
    _version(con, 2, "b", ["Page 1 of 3\nFake rule one applies\nto adults. Fake rule two needs a prior visit.",
                           "Page 2 of 3\nFake limit is 6 units per day."])
    d = diff.diff_versions(con, 1, 2)
    assert d["n_changes"] == 1
    ch = d["changes"][0]
    assert "4 units" in ch["old"][0] and "6 units" in ch["new"][0] and ch["new_location"] == "page 2"


def test_mask_removes_cpt_descriptions_keeps_codes():
    t = "99990 Fake licensed description text here\n99991 Another fake description"
    m = mask(t)
    assert "licensed" not in m and "Another" not in m
    assert "99990" in m and "99991" in m and MASK in m
    assert mask("Fake sleeve procedure 99990") == "Fake sleeve procedure 99990"
    assert "licensed" not in mask_obj({"sides": [{"quote": "99990 Fake licensed words"}]})["sides"][0]["quote"]
