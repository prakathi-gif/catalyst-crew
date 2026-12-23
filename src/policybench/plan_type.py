"""Plan type from the document's own scope text, never from the URL folder.

Some UnitedHealthcare commercial policies live in a folder named "surest",
so the URL is ignored on purpose. Returns a value, a status and the quote it
was decided from.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

COMMERCIAL = "commercial"
MEDICARE_ADVANTAGE = "medicare_advantage"
MEDICAID = "medicaid"
MEDICARE_FFS = "medicare_ffs"


@dataclass
class PlanType:
    value: str | None
    status: str  # stated | needs_review
    quote: str | None


def _scope_text(flat: str) -> str | None:
    # UHC: "Application" heading (skip the table-of-contents line with dots)
    for m in re.finditer(r"\bApplication\b(?!\s*\.{3})", flat):
        seg = flat[m.end(): m.end() + 500]
        if re.search(r"appl(?:y|ies) to", seg, re.I):
            return seg
    # Aetna payment policies: "Applies to: ..."
    m = re.search(r"Applies to:\s*(.{0,300})", flat)
    if m:
        return m.group(1)
    # Cigna: "The following Coverage Policy applies to ..."
    m = re.search(r"(The following Coverage Policy applies to[^.]{0,200}\.)", flat)
    if m:
        return m.group(1)
    return None


def classify(text: str, url: str = "", payer: str = "") -> PlanType:
    if payer == "Medicare":
        return PlanType(MEDICARE_FFS, "stated", None)
    flat = re.sub(r"\s+", " ", text)
    scope = _scope_text(flat)
    if not scope:
        return PlanType(None, "needs_review", None)
    quote = scope.strip()[:240]
    s = scope.lower()
    if "commercial" in s:
        return PlanType(COMMERCIAL, "stated", quote)
    if "health benefit plans administered by cigna" in s:
        return PlanType(COMMERCIAL, "stated", quote)
    if "medicare advantage" in s:
        return PlanType(MEDICARE_ADVANTAGE, "stated", quote)
    if "medicaid" in s or "community plan" in s:
        return PlanType(MEDICAID, "stated", quote)
    return PlanType(None, "needs_review", quote)
