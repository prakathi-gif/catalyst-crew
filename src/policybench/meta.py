"""Header facts from a document's own text: policy number, title and dates.

Effective, last-review and next-review dates are kept separate. A date that
the text does not state stays None ("not stated" is not "no").
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime

_MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DATE = rf"(\d{{1,2}}/\d{{1,2}}/\d{{4}}|(?:{_MONTHS}) \d{{1,2}}, \d{{4}}|(?:{_MONTHS}),? \d{{4}})"


def to_iso(raw: str | None) -> str | None:
    """'12/01/2026', 'December 1, 2026' -> '2026-12-01'; 'June, 2021' -> '2021-06'."""
    if not raw:
        return None
    raw = raw.strip()
    for fmt in ("%m/%d/%Y", "%B %d, %Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    for fmt in ("%B, %Y", "%B %Y"):
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m")
        except ValueError:
            pass
    return None


@dataclass
class Header:
    policy_number: str | None = None
    title: str | None = None
    effective_date: str | None = None
    last_review_date: str | None = None
    next_review_date: str | None = None


def _find(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text)
    return m.group(1).strip() if m else None


def extract_header(text: str, url: str = "") -> Header:
    flat = re.sub(r"\s+", " ", text)
    # PDFs: header facts are at the top. Aetna pages put "Policy History" after
    # long navigation text, so HTML is searched in full (patterns are strict).
    head = flat if url.endswith(".html") else flat[:6000]
    h = Header()
    h.policy_number = (
        _find(r"Policy Number:?\s*(\d{4}[A-Z]\w+|MP\.\S+)", head)
        or _find(r"Coverage Policy Number\s*\.*\s*(\w+)", head)
        or _find(r"/(\d{4})\.html$", url)  # Aetna CPB number is the page name
    )
    h.effective_date = to_iso(
        _find(r"Effective Date\s*:?\s*\.*\s*" + DATE, head) or _find(r"Effective:\s*" + DATE, head)
    )
    h.last_review_date = to_iso(_find(r"Last Review\s*:?\s*" + DATE, head))
    h.next_review_date = to_iso(_find(r"Next Review(?: Date)?\s*:?\s*\.*\s*" + DATE, head))
    return h


def extract_ncd_header(body: bytes) -> Header:
    d = json.loads(body)["data"][0]
    return Header(
        policy_number=f"NCD {d['document_display_id']} v{d['document_version']}",
        title=d.get("title"),
        effective_date=to_iso(d.get("effective_date")),
        last_review_date=None,
        next_review_date=None,
    )
