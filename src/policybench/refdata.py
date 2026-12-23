"""Reference code lists and code checks.

- ICD-10-CM: loaded from the CDC/NCHS file the owner downloaded by hand
  (data/refdata/icd10cm/<version>/*.zip). Only the code column is used.
- HCPCS Level II: no official list is reachable from our network, so HCPCS
  codes are checked by format and presence in the source text (like CPT).
- NCCI PTP/MUE: optional; if files are ever placed in data/refdata/ncci_*,
  a loader can be added without changing callers.
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import time
import zipfile
from pathlib import Path

from . import DATA

REFDATA = DATA / "refdata"

CPT_RE = re.compile(r"^\d{4}[0-9FTU]$")          # 5 digits, or Category II/III/PLA suffix
HCPCS_RE = re.compile(r"^[A-CEGHJ-MP-V]\d{4}$")    # Level II letter + 4 digits
ICD10_RE = re.compile(r"^[A-TV-Z]\d[0-9A-Z](?:\.?[0-9A-Z]{1,4})?$")


def norm_icd10(code: str) -> str:
    return code.replace(".", "").strip().upper()


def load_icd10(zip_path: Path) -> set[str]:
    codes: set[str] = set()
    with zipfile.ZipFile(zip_path) as z:
        names = [n for n in z.namelist() if re.search(r"icd10cm[-_]codes[-_]\d{4}\.txt$", n)]
        if not names:
            raise ValueError(f"no icd10cm-codes-YYYY.txt in {zip_path.name}")
        for line in z.read(names[0]).decode("latin-1").splitlines():
            code = line[:8].strip()
            if code:
                codes.add(norm_icd10(code))
    return codes


def find_icd10_zip(root: Path = REFDATA) -> Path | None:
    zips = sorted((root / "icd10cm").glob("*/*.zip"))
    return zips[-1] if zips else None


def register(con: sqlite3.Connection, name: str, version: str, path: Path, n_codes: int) -> None:
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    con.execute(
        "INSERT INTO refdata(name, version, sha256, path, n_codes, loaded_at) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(name, version) DO UPDATE SET sha256=excluded.sha256, n_codes=excluded.n_codes",
        (name, version, sha, str(path), n_codes, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
    )
    con.commit()


class CodeChecker:
    """Code checks used later to compute confidence (never the LLM's own)."""

    def __init__(self, icd10: set[str] | None):
        self.icd10 = icd10

    def icd10_valid(self, code: str) -> bool | None:
        """True/False against the official list; None if the list is unavailable."""
        if self.icd10 is None:
            return None
        return norm_icd10(code) in self.icd10

    @staticmethod
    def cpt_format_ok(code: str) -> bool:
        return bool(CPT_RE.match(code.strip()))

    @staticmethod
    def hcpcs_format_ok(code: str) -> bool:
        return bool(HCPCS_RE.match(code.strip().upper()))

    @staticmethod
    def present_in(code: str, source_text: str) -> bool:
        return re.search(rf"(?<![A-Za-z0-9]){re.escape(code.strip())}(?![A-Za-z0-9])", source_text) is not None
