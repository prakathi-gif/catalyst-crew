"""Citation checker, computed confidence and variation engine on clearly fake data."""
import datetime as dt

from policybench import compare
from policybench.records import Extraction, FieldValue, Indication
from policybench.refdata import CodeChecker
from policybench.textnorm import norm
from policybench.verify import verify_and_merge

SEGS = [("page 1", "FAKE PAYER POLICY\nAdults with BMI \u2265 40 kg/m2 qualify.\nGizmo\u2122 procedure is unproven."),
        ("page 2", "Applicable Codes\n99999 FAKE-CODE\nE66.01")]


def ex(name, **fields):
    return Extraction(source_id="t|Fake|policy", sha256="x", extractor=name,
                      fields={k: FieldValue(**v) for k, v in fields.items()})


def test_norm_removes_trademark_before_nfkc():
    assert norm("Gizmo\u2122 procedure") == "gizmo procedure"


def test_accept_correct_reject():
    runs = [ex("a", bmi={"value": 40, "status": "stated", "quote": "BMI \u2265 40", "location": "page 1"}),
            ex("b", bmi={"value": 40, "status": "stated", "quote": "BMI \u2265 40 kg/m2", "location": "page 2"},
               made_up={"value": "covered", "status": "stated", "quote": "this text is not in the source",
                        "location": "page 1"})]
    merged, _, log = verify_and_merge(runs, SEGS, CodeChecker(None))
    assert log["accepted"] == 1 and log["corrected"] == 1 and log["rejected"] == 1
    assert merged["bmi"]["confidence_parts"]["agreement"] == 1.0
    assert merged["made_up"]["status"] == "needs_review"
    assert merged["made_up"]["confidence"] < 0.5


def test_disagreement_goes_to_review():
    runs = [ex("a", bmi={"value": 40, "status": "stated", "quote": "BMI \u2265 40", "location": "page 1"}),
            ex("b", bmi={"value": 35, "status": "stated", "quote": "BMI \u2265 40", "location": "page 1"})]
    merged, _, _ = verify_and_merge(runs, SEGS, CodeChecker(None))
    assert merged["bmi"]["status"] == "needs_review"
    assert merged["bmi"]["confidence_parts"]["agreement"] == 0.0


def test_codes_not_in_source_are_removed():
    runs = [ex("a", procedure_codes={"value": ["99999", "12345"], "status": "stated", "quote": "code table",
                                     "location": "page 2"})]
    merged, _, log = verify_and_merge(runs, SEGS, CodeChecker(None))
    assert merged["procedure_codes"]["value"] == ["99999"]
    assert merged["procedure_codes"]["check"] == "corrected"


def test_indication_quote_with_trademark_is_accepted():
    e = Extraction(source_id="t|Fake|policy", sha256="x", extractor="b", indications=[
        Indication(procedure="gizmo", decision=FieldValue(value="unproven", status="stated",
                                                          quote="Gizmo\u2122 procedure is unproven", location="page 1"))])
    _, inds, _ = verify_and_merge([e], SEGS, CodeChecker(None))
    assert inds[0]["decision"]["check"] == "accepted"


def _rec(payer, fields, inds=()):
    return {"source_id": f"t|{payer}|policy", "url": f"https://example.invalid/{payer}", "fields": fields,
            "indications": list(inds)}


def _f(v, status="stated", conf=1.0):
    return {"value": v, "status": status, "check": "accepted" if status == "stated" else "no_quote_needed",
            "quote": "q" if status == "stated" else None, "location": "page 1", "confidence": conf,
            "confidence_parts": {}}


def test_conflict_gap_and_population_kept_apart():
    recs = {"FakeA": _rec("FakeA", {"adult_bmi_alone": _f(40), "prior_authorization": _f("required")},
                          [{"procedure": "gizmo", "population": "adult", "decision": _f("covered"), "codes": []}]),
            "FakeB": _rec("FakeB", {"adult_bmi_alone": _f(35), "prior_authorization": _f(None, "not_stated")},
                          [{"procedure": "gizmo", "population": "adolescent", "decision": _f("unproven"), "codes": []}])}
    out = compare.all_findings({"bariatric_surgery": recs}, dt.date(2026, 1, 1))
    kinds = {(f["field"], f["kind"]) for f in out}
    assert ("adult_bmi_alone", "conflict") in kinds
    assert ("prior_authorization", "gap") in kinds
    # adult vs adolescent decisions must never become a conflict
    assert not any(f["field"] == "indication" and f["kind"] == "conflict" for f in out)
    bmi = next(f for f in out if f["field"] == "adult_bmi_alone")
    assert bmi["score_breakdown"]["size"] > 0 and all(s["url"] for s in bmi["sides"])
    assert out[0]["kind"] == "conflict"


def test_rejected_facts_are_not_compared():
    bad = _f(30); bad["check"] = "rejected"
    recs = {"FakeA": _rec("FakeA", {"adult_bmi_alone": _f(40)}), "FakeB": _rec("FakeB", {"adult_bmi_alone": bad})}
    out = compare.all_findings({"bariatric_surgery": recs}, dt.date(2026, 1, 1))
    assert not any(f["field"] == "adult_bmi_alone" for f in out)
