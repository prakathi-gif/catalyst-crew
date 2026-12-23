"""Shared fixtures. Every document here is FAKE and invented for tests only;
none of it is real policy text."""
from __future__ import annotations

import httpx
import pymupdf
import pytest

FAKE_HOST = "fake-payer.example"


def make_pdf(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((50, 72), text, fontsize=9)
    return doc.tobytes()


FAKE_UHC_STYLE_PAGES = [
    "FAKE PAYER Commercial Medical Policy\nTest Procedure\nPolicy Number: 2099T0001AA\n"
    "Effective Date: January 1, 2099\nTable of Contents\nApplication ......... 1\n"
    "Application\nFAKE PAYER Commercial\nThis Medical Policy applies to FAKE PAYER Commercial benefit plans.\n",
    "Coverage Rationale\nThe fake test procedure is covered for fake condition Z99.\nCodes 99999 0000T\n",
]

FAKE_HTML = b"""<html><body>
<h1>FAKE Clinical Policy Bulletin</h1>
<p>Number: 9999</p><p>Last Review 02/03/2098 Effective: 01/01/2090 Next Review: 02/03/2099</p>
<h2>Policy</h2><p>FAKE criteria one.</p>
<h3>Medical Necessity</h3><ul><li>FAKE criterion A</li><li>FAKE criterion B</li>
<li>FAKE lead-in with sub-list:<ul><li>FAKE sub-item 1</li></ul></li></ul>
<h2>Background</h2><p>FAKE background text.</p>
</body></html>"""


class FakeWeb:
    """An in-memory web server: url -> (status, body, headers)."""

    def __init__(self, routes: dict[str, tuple[int, bytes, dict]]):
        self.routes = routes
        self.hits: list[str] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.hits.append(url)
        status, body, headers = self.routes.get(url, (404, b"not found", {}))
        if "If-None-Match" in request.headers and headers.get("etag") == request.headers["If-None-Match"]:
            return httpx.Response(304, headers=headers, request=request)
        return httpx.Response(status, content=body, headers=headers, request=request)

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self.handler), follow_redirects=True)


@pytest.fixture
def fake_pdf() -> bytes:
    return make_pdf(FAKE_UHC_STYLE_PAGES)
