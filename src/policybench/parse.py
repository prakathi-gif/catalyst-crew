"""Turn raw PDF / HTML / Coverage-API JSON into located text segments.

A segment's `loc` is what a citation points to:
- PDF:  "page N"
- HTML: "section: Heading > Subheading"
- NCD JSON: "field: indications_limitations"
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

import pymupdf
from bs4 import BeautifulSoup


@dataclass
class Segment:
    loc: str
    text: str


@dataclass
class ParsedDoc:
    kind: str  # pdf | html | ncd_json
    segments: list[Segment] = field(default_factory=list)
    # whole-page text in reading order, used only for header facts (dates and
    # scope often sit in elements that are not paragraphs)
    page_text: str = ""

    @property
    def full_text(self) -> str:
        return "\n".join(s.text for s in self.segments)

    @property
    def header_text(self) -> str:
        return self.page_text or self.full_text


def detect_kind(content_type: str, body: bytes, url: str = "") -> str:
    if body[:4] == b"%PDF" or "pdf" in content_type:
        return "pdf"
    if "json" in content_type or "api.coverage.cms.gov" in url:
        return "ncd_json"
    return "html"


def parse_pdf(body: bytes) -> ParsedDoc:
    doc = pymupdf.open(stream=body, filetype="pdf")
    segs = [Segment(f"page {i + 1}", page.get_text()) for i, page in enumerate(doc)]
    return ParsedDoc("pdf", segs)


_HEADINGS = ["h1", "h2", "h3", "h4"]
_BLOCKS = ("p", "li", "td", "th", "dd", "dt", "pre", "ul", "ol", "table", "div")


def _own_text(el) -> str:
    """Text of a block element without the text of nested blocks (those are
    captured on their own), so a list item that introduces a sub-list keeps
    its lead-in sentence."""
    parts = []
    for child in el.children:
        if getattr(child, "name", None) in _BLOCKS:
            continue
        parts.append(child.get_text(" ", strip=True) if hasattr(child, "get_text") else str(child).strip())
    return " ".join(p for p in parts if p)


def parse_html(body: bytes) -> ParsedDoc:
    soup = BeautifulSoup(body, "html.parser")
    for t in soup(["script", "style", "noscript", "nav", "footer", "header"]):
        t.decompose()
    root = soup.body or soup
    page_text = root.get_text("\n", strip=True)
    path: list[str] = []
    segs: list[Segment] = []
    buf: list[str] = []

    def flush() -> None:
        text = "\n".join(x for x in buf if x)
        if text.strip():
            segs.append(Segment("section: " + (" > ".join(path) or "(top)"), text))
        buf.clear()

    for el in root.find_all(True):
        if el.name in _HEADINGS:
            flush()
            level = _HEADINGS.index(el.name)
            path[:] = path[:level] + [el.get_text(" ", strip=True)[:80]]
        elif el.name in ("p", "li", "td", "th", "dd", "dt", "pre"):
            buf.append(_own_text(el) if el.find(list(_BLOCKS)) else el.get_text(" ", strip=True))
    flush()
    # Header facts (policy number, review dates) sit outside paragraphs on
    # Aetna pages; keep those lines as their own citable segment.
    lines = page_text.split("\n")
    keep = [i for i, l in enumerate(lines)
            if re.match(r"(Number:|Last Review|Effective:|Next Review|Policy History)", l.strip())]
    hdr = []
    for i in keep:
        hdr.extend(lines[i:i + 2])
    if hdr:
        segs.insert(0, Segment("section: (policy header)", "\n".join(dict.fromkeys(hdr))))
    return ParsedDoc("html", segs, page_text)


_TAG = re.compile(r"<[^>]+>")


def parse_ncd_json(body: bytes) -> ParsedDoc:
    data = json.loads(body)["data"][0]
    segs = []
    for key in ("title", "benefit_category", "item_service_description", "indications_limitations",
                "reasons_for_denial", "other_text", "cross_reference"):
        val = data.get(key)
        if val:
            text = str(val)
            for _ in range(2):  # the API escapes its HTML once; unescape, then strip tags
                text = BeautifulSoup(text, "html.parser").get_text("\n", strip=True)
            segs.append(Segment(f"field: {key}", text))
    return ParsedDoc("ncd_json", segs)


def parse(content_type: str, body: bytes, url: str = "") -> ParsedDoc:
    kind = detect_kind(content_type, body, url)
    return {"pdf": parse_pdf, "html": parse_html, "ncd_json": parse_ncd_json}[kind](body)
