"""Plain-text labeling form parser, on a clearly fake filled-in form."""
from policybench import labelform

FAKE = """LABELING FORM - fake
Q1. [VX.policy_number] Policy number exactly as printed
ANSWER: FAKE-123
WHERE (optional): page 1
Q2. [VX.effective_date] Effective date of this version
ANSWER: NOT STATED
Q3. [VX.plan_type] Which plan type does the document say it applies to?
   A) commercial   B) medicare advantage   C) medicaid   D) not stated
ANSWER (letter): a
Q4. [VX.procedure_codes] All CPT/HCPCS codes listed in the document's code tables
ANSWER: 99990, 99991
Q5. [VX.prior_authorization] Does THIS document say prior authorization is required?
   A) required   B) not required   C) not stated
ANSWER (letter): C
Q6. [VX.vendor_deferral] Does the policy hand its main criteria to a vendor tool?
   A) none   B) InterQual   C) MCG   D) eviCore   E) other
ANSWER (letter):
"""


def test_parse_fake_form(tmp_path):
    p = tmp_path / "labeler_x_form.txt"
    p.write_text(FAKE, encoding="utf-8")
    r = labelform.parse(p)["VX"]
    assert r["policy_number"] == {"answer": "FAKE-123", "status": "stated"}
    assert r["effective_date"]["status"] == "not_stated"
    assert r["plan_type"]["answer"] == "commercial"
    assert r["procedure_codes"]["answer"] == "99990, 99991"
    assert r["prior_authorization"]["status"] == "not_stated"
    assert "vendor_deferral" not in r   # unanswered: left out, not counted
