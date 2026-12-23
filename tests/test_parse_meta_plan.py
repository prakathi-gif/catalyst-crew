import json

from policybench import meta, parse, plan_type
from conftest import FAKE_HTML


def test_pdf_segments_are_located_by_page(fake_pdf):
    doc = parse.parse("application/pdf", fake_pdf)
    assert doc.kind == "pdf"
    assert [s.loc for s in doc.segments] == ["page 1", "page 2"]
    assert "fake condition Z99" in doc.segments[1].text


def test_html_segments_are_located_by_heading_path():
    doc = parse.parse("text/html", FAKE_HTML)
    locs = [s.loc for s in doc.segments]
    assert "section: FAKE Clinical Policy Bulletin > Policy > Medical Necessity" in locs
    mn = next(s for s in doc.segments if s.loc.endswith("Medical Necessity"))
    assert "FAKE criterion A" in mn.text
    # a list item that introduces a sub-list keeps its own sentence
    assert "FAKE lead-in with sub-list:" in mn.text and "FAKE sub-item 1" in mn.text


def test_ncd_json_segments_by_field():
    body = json.dumps({"data": [{"title": "FAKE NCD", "indications_limitations": "&lt;p&gt;FAKE rule&lt;/p&gt;",
                                 "document_display_id": "999.9", "document_version": 2,
                                 "effective_date": "01/02/2099"}]}).encode()
    doc = parse.parse("application/json", body, "https://api.coverage.cms.gov/v1/data/ncd/")
    assert doc.kind == "ncd_json"
    assert any(s.loc == "field: indications_limitations" and s.text == "FAKE rule" for s in doc.segments)
    h = meta.extract_ncd_header(body)
    assert h.policy_number == "NCD 999.9 v2" and h.effective_date == "2099-01-02"


def test_dates_are_normalised_and_kept_separate(fake_pdf):
    h = meta.extract_header(parse.parse("application/pdf", fake_pdf).full_text)
    assert h.policy_number == "2099T0001AA"
    assert h.effective_date == "2099-01-01"
    assert h.last_review_date is None and h.next_review_date is None  # not stated stays None

    h2 = meta.extract_header(parse.parse("text/html", FAKE_HTML).full_text, "https://x/cpb/9999.html")
    assert h2.policy_number == "9999"
    assert (h2.effective_date, h2.last_review_date, h2.next_review_date) == ("2090-01-01", "2098-02-03", "2099-02-03")


def test_to_iso_formats():
    assert meta.to_iso("7/15/2026") == "2026-07-15"
    assert meta.to_iso("December 1, 2026") == "2026-12-01"
    assert meta.to_iso("June, 2021") == "2021-06"
    assert meta.to_iso("not a date") is None


def test_plan_type_from_application_text_not_url(fake_pdf):
    text = parse.parse("application/pdf", fake_pdf).full_text
    # URL folder says "surest" but the document says Commercial: text wins.
    pt = plan_type.classify(text, url="https://x/surest/fake.pdf")
    assert pt.value == plan_type.COMMERCIAL and pt.status == "stated"
    assert "Commercial" in pt.quote


def test_plan_type_medicare_advantage_only():
    text = "Application This policy applies to FAKE PAYER Medicare Advantage plans only."
    assert plan_type.classify(text).value == plan_type.MEDICARE_ADVANTAGE


def test_plan_type_missing_scope_needs_review():
    pt = plan_type.classify("FAKE text with no scope statement at all.")
    assert pt.value is None and pt.status == "needs_review"
