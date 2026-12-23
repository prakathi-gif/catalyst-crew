"""Plain-text labeling form (opens in Notepad) as an alternative to the Excel
workbook. Multiple choice where the answer is one of a fixed list; short
typed answers otherwise. The form shows questions only - never anything the
pipeline extracted - so labels cannot be steered by our output.

    python -m policybench labelform labeler_1 labeler_2 --policies V1 V2
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

from . import ROOT, db
from .fields import COMMON

VAL = ROOT / "validation"
LABELS = VAL / "labels"
FORM_FIELDS = ["policy_number", "effective_date", "plan_type", "procedure_codes", "prior_authorization",
               "vendor_deferral"]
LETTERS = "ABCDEFG"
NOT_STATED_WORDS = {"not stated", "not_stated", "notstated", "ns", "none stated"}

HEADER = """LABELING FORM - {labeler}
=====================================================================
Rules (full guide: validation/GUIDE.md):
 * Work ALONE. Do not look at the other labeler's answers. Do not use AI.
 * Read the document itself (path below). Answer only from what it says.
 * "Not stated" is NOT the same as "no". If the document does not say it,
   choose the "not stated" option (or type NOT STATED).
 * Type your answer after "ANSWER:" on the same line. Save the file (Ctrl+S).
 * For multiple choice, type just the letter (e.g. A).
 * WHERE is optional: the page number (PDF) or section name (web page).
=====================================================================
"""


def _field(key):
    return next(f for f in COMMON if f.key == key)


def _block(pid: str, pol_row, n0: int) -> list[str]:
    out = ["", "#" * 69, f"POLICY {pid}  -  {pol_row['payer']}  -  {pol_row['topic']}",
           f"Open this file : {Path(pol_row['raw_path']).resolve()}",
           f"Web address    : {pol_row['url']}",
           f"Fingerprint    : {pol_row['sha256'][:16]}", "#" * 69]
    for i, key in enumerate(FORM_FIELDS, n0):
        f = _field(key)
        out += ["", f"Q{i}. [{pid}.{key}] {f.question}"]
        if f.allowed:
            choices = list(f.allowed)
            if "not_stated" not in choices and key != "vendor_deferral":
                choices.append("not_stated")
            out.append("   " + "   ".join(f"{LETTERS[j]}) {c.replace('_', ' ')}" for j, c in enumerate(choices)))
            out.append("ANSWER (letter): ")
        else:
            hint = {"policy_number": "copy it exactly as printed",
                    "effective_date": "copy it as printed, e.g. 1/31/2099",
                    "procedure_codes": "list every CPT/HCPCS code in the code table(s), separated by commas; "
                                       "a range may be written as printed, e.g. 99990-99992"}[key]
            out.append(f"   ({hint}; if the document does not state it, type NOT STATED)")
            out.append("ANSWER: ")
        out.append("WHERE (optional): ")
    return out


def build(labeler: str, policies: list[str]) -> Path:
    LABELS.mkdir(parents=True, exist_ok=True)
    path = LABELS / f"{labeler}_form.txt"
    if path.exists():
        raise FileExistsError(f"{path} already exists; not overwriting someone's answers")
    pols = {p["id"]: p for p in tomllib.loads((VAL / "policies.toml").read_text(encoding="utf-8"))["policy"]}
    con = db.connect()
    lines = [HEADER.format(labeler=labeler)]
    n = 1
    for pid in policies:
        row = con.execute("""SELECT v.raw_path, v.sha256, s.payer, s.topic, s.url FROM versions v
                             JOIN sources s USING(source_id) WHERE v.source_id=? AND v.is_current=1""",
                          (pols[pid]["source_id"],)).fetchone()
        lines += _block(pid, row, n)
        n += len(FORM_FIELDS)
    lines += ["", "END OF FORM - save the file and tell the team you are done.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


Q_RE = re.compile(r"^Q\d+\. \[(\w+)\.(\w+)\]")


def parse(path: Path) -> dict[str, dict[str, dict]]:
    """{policy_id: {field: {"answer", "status"}}} in the same shape as the workbook reader.
    Unanswered questions are left out (not counted)."""
    out: dict[str, dict[str, dict]] = {}
    pid = key = None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = Q_RE.match(line)
        if m:
            pid, key = m.group(1), m.group(2)
            continue
        if key and line.startswith("ANSWER"):
            ans = line.split(":", 1)[1].strip()
            if not ans:
                key = None
                continue
            f = _field(key)
            if f.allowed:
                choices = list(f.allowed)
                if "not_stated" not in choices and key != "vendor_deferral":
                    choices.append("not_stated")
                letter = ans[:1].upper()
                val = choices[LETTERS.index(letter)] if letter in LETTERS[:len(choices)] else ans.lower()
            else:
                val = ans
            ns = str(val).strip().lower() in NOT_STATED_WORDS | {"not_stated"} or (key == "vendor_deferral" and val == "none")
            out.setdefault(pid, {})[key] = {"answer": None if ns else val, "status": "not_stated" if ns else "stated"}
            key = None
    return out
