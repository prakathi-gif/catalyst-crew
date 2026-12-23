"""Text normalisation shared by the citation checker and the extractors.

Only layout noise is removed (spacing, line breaks, dash and quote variants,
dot leaders, trademark signs, case). Words and numbers are never changed, so
a quote that matches after normalisation is really in the source.
"""
from __future__ import annotations

import re
import unicodedata

_DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2212"), "-")
_QUOTES = {ord("\u2018"): "'", ord("\u2019"): "'", ord("\u201c"): '"', ord("\u201d"): '"'}


def norm(s: str) -> str:
    s = s.replace("\u00ae", "").replace("\u2122", "")   # before NFKC, which turns TM-sign into "TM"
    s = unicodedata.normalize("NFKC", s)
    s = s.translate(_DASHES).translate(_QUOTES)
    s = re.sub(r"\.{2,}", "..", s)            # dot leaders in tables of contents / headers
    s = re.sub(r"[\u25aa\u2022\uf0b7\uf0a7\uf0d8\uf0fc\uf0dc]", " ", s)  # bullet glyphs
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()
