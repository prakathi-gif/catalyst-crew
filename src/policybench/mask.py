"""Mask licensed text before anything is stored in results/ or shown.

CPT code numbers may be shown; CPT descriptions may not. Any text that
follows a CPT-format code (5 characters, e.g. 12345 / 1234F / 1234T) up to
the next code or line end is replaced. Masking is applied AFTER the citation
check, so it never affects whether a quote is found in the source.
"""
from __future__ import annotations

import re

CODE = r"\b\d{4}[0-9FTU]\b"
_DESC = re.compile(rf"({CODE})([ \t]+)(?=[A-Za-z(])([^\n]*?)(?=[ \t]+{CODE}|\n|$)")
MASK = "[description masked]"


def mask(text: str | None) -> str | None:
    if not text:
        return text
    return _DESC.sub(lambda m: f"{m.group(1)}{m.group(2)}{MASK}", text)


def mask_obj(obj):
    """Mask every 'quote' string and every string in diff text lists."""
    if isinstance(obj, dict):
        return {k: (mask(v) if k == "quote" and isinstance(v, str)
                    else [mask(x) if isinstance(x, str) else mask_obj(x) for x in v] if k in ("old", "new") and isinstance(v, list)
                    else mask_obj(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [mask_obj(x) for x in obj]
    return obj
