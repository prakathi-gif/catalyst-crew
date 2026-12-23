"""Label scoring on clearly fake workbooks (no real labels are created)."""
from openpyxl import Workbook

from policybench import evaluate


def fake_book(path, rows):
    wb = Workbook(); ws = wb.active; ws.title = "VX"
    ws.cell(3, 1, "field")
    for i, (k, ans, st) in enumerate(rows, 4):
        ws.cell(i, 1, k); ws.cell(i, 4, ans); ws.cell(i, 5, st)
    wb.save(path)


def test_agreement_gold_and_scores(tmp_path):
    a, b = tmp_path / "labeler_a.xlsx", tmp_path / "labeler_b.xlsx"
    fake_book(a, [("policy_number", "FAKE-1", "stated"), ("procedure_codes", "99991, 99992, 99993", "stated"),
                  ("vendor_deferral", "none", "not_stated"), ("prior_authorization", "required", "stated")])
    fake_book(b, [("policy_number", "fake-1", "stated"), ("procedure_codes", "99991 99992 99993", "stated"),
                  ("vendor_deferral", "", "not_stated"), ("prior_authorization", "", "not_stated")])
    labelers = {"a": evaluate.read_workbook(a), "b": evaluate.read_workbook(b)}
    gold, agr = evaluate.gold_labels(labelers, None)
    assert agr["rows_labeled_by_both"] == 4 and agr["rows_agreed"] == 3
    assert agr["unresolved"] == ["VX.prior_authorization"]
    records = {"t|Fake|policy": {"fields": {
        "policy_number": {"value": "FAKE-1", "status": "stated"},
        "procedure_codes": {"value": ["99991", "99992", "99994"], "status": "stated"},
        "vendor_deferral": {"value": None, "status": "not_stated"}}}}
    res = {r["field"]: r for r in evaluate.score(gold, records, [{"id": "VX", "source_id": "t|Fake|policy"}])}
    assert res["policy_number"]["precision"] == 1.0
    assert res["procedure_codes"]["tp"] == 2 and res["procedure_codes"]["fp"] == 1 and res["procedure_codes"]["fn"] == 1
    assert res["vendor_deferral"]["fp"] == 0 and res["vendor_deferral"]["fn"] == 0
