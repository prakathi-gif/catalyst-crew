"""Build blank labeling workbooks (one per labeler). Answer cells are left
EMPTY on purpose: labels are created by people, never by this code or an AI.

    python -m policybench labelkit
"""
from __future__ import annotations

import tomllib
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from . import ROOT, db
from .fields import fields_for

VALIDATION = ROOT / "validation"
COLUMNS = ["field", "question", "allowed values / format", "ANSWER", "STATUS", "QUOTE (short, copied exactly)",
           "LOCATION (page N or section name)", "notes"]
WIDTHS = [26, 48, 34, 28, 14, 60, 26, 30]
YELLOW = PatternFill("solid", fgColor="FFF2CC")


def load_policies(path: Path = VALIDATION / "policies.toml") -> list[dict]:
    return tomllib.loads(path.read_text(encoding="utf-8"))["policy"]


def build(labeler: str, out_dir: Path = VALIDATION / "labels", con=None) -> Path:
    con = con or db.connect()
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    lines = [
        f"Labeler: {labeler}",
        "Read validation/GUIDE.md first.",
        "Work ALONE. Do not look at the other labeler's file. Do not use ChatGPT or any AI.",
        "Fill only the yellow columns: ANSWER, STATUS, QUOTE, LOCATION (and notes if useful).",
        "STATUS = stated (the document says it) or not_stated (the document does not say it).",
        "If not_stated: leave ANSWER, QUOTE and LOCATION empty.",
        "Open the document from the 'local file' path on each sheet, so everyone reads the same version.",
    ]
    for i, l in enumerate(lines, 1):
        ws.cell(i, 1, l)
    ws.column_dimensions["A"].width = 110

    for pol in load_policies():
        row = con.execute(
            """SELECT s.topic, s.payer, s.url, v.raw_path, v.sha256 FROM sources s
               JOIN versions v ON v.source_id=s.source_id AND v.is_current=1 WHERE s.source_id=?""",
            (pol["source_id"],)).fetchone()
        if row is None:
            raise RuntimeError(f"{pol['source_id']} has not been ingested yet")
        sh = wb.create_sheet(pol["id"])
        info = [("policy id", pol["id"]), ("payer", row["payer"]), ("topic", row["topic"]),
                ("web address", row["url"]), ("local file", str(Path(row["raw_path"]).resolve())),
                ("file fingerprint (sha256)", row["sha256"])]
        for r, (k, v) in enumerate(info, 1):
            sh.cell(r, 1, k).font = Font(bold=True)
            sh.cell(r, 2, v)
        hdr = len(info) + 2
        for c, name in enumerate(COLUMNS, 1):
            cell = sh.cell(hdr, c, name)
            cell.font = Font(bold=True)
            sh.column_dimensions[cell.column_letter].width = WIDTHS[c - 1]
        status_dv = DataValidation(type="list", formula1='"stated,not_stated"', allow_blank=True)
        sh.add_data_validation(status_dv)
        for r, f in enumerate(fields_for(row["topic"]), hdr + 1):
            sh.cell(r, 1, f.key)
            sh.cell(r, 2, f.question).alignment = Alignment(wrap_text=True)
            hint = (" | ".join(f.allowed) if f.allowed else f.fmt) + f"   [{f.kind}]"
            sh.cell(r, 3, hint).alignment = Alignment(wrap_text=True)
            for c in (4, 5, 6, 7):
                sh.cell(r, c).fill = YELLOW
            status_dv.add(sh.cell(r, 5))
            if f.allowed:
                dv = DataValidation(type="list", formula1='"' + ",".join(f.allowed) + '"', allow_blank=True)
                sh.add_data_validation(dv)
                dv.add(sh.cell(r, 4))
        sh.freeze_panes = sh.cell(hdr + 1, 4)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{labeler}.xlsx"
    if out.exists():
        raise FileExistsError(f"{out} exists; refusing to overwrite a labeler's work")
    wb.save(out)
    return out
