"""AI extraction run B for the two payment topics (4 documents).

Produced by Claude Opus 5.5 in a Claude Code session on 2026-12-23,
following the frozen prompt prompts/extract_v1.md, by reading the stored
text of each document (the exact version fingerprinted in the database).
Saved as cached provider responses in results/ai_runs/. Nothing here is
trusted: every quote is re-checked by src/policybench/verify.py, and
confidence is computed by code.

pay_telehealth|UnitedHealthcare|payment is held-out validation policy V4.
This run IS the held-out extraction; neither the prompt nor the rules were
changed after reading it.

    python tools/ai_run_payment.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_run_bariatric import N, R, S, fv, write_runs  # noqa: E402

RUNS = {
    "pay_telehealth|UnitedHealthcare|payment": dict(fields={
        "plan_type": fv("commercial", S, "This Reimbursement Policy applies to all UnitedHealthcare Commercial benefit plans.", "page 1"),
        "policy_number": fv("2026R0046A", S, "Policy Number 2026R0046A", "page 1"),
        "effective_date": fv(status=N), "last_review_date": fv(status=N), "next_review_date": fv(status=N),
        "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
        "telehealth_modifiers": fv(["95", "GT", "GQ", "G0", "93"], S, "Modifiers 95, GT, GQ and G0 are not required to identify Telehealth services", "page 2"),
        "telehealth_modifier_required": fv("no", S, "Modifiers 95, GT, GQ and G0 are not required to identify Telehealth services but are accepted as informational", "page 2"),
        "place_of_service_codes": fv(["02", "10"], S, "reported with either place of service POS 02 or 10", "page 2"),
        "audio_only_payable": fv("yes", S, "which are appropriate for reporting real-time, interactive audio-only Telehealth, when appended with modifier 93, and reported with POS 02 or 10", "page 3"),
        "asynchronous_payable": fv(status=N),
        "originating_site_fee_payable": fv("conditional", S, "Q3014 is not reimbursable when the Distant Site claim is reported with a POS 10", "page 2"),
        "payment_effect": fv("Audio-only codes with modifier 93 outside the AMA audio-only list are not paid; the originating-site fee is not paid when the patient is at home (POS 10).", S,
                             "CPT codes reported with modifier 93 that are not included in Appendix T of the CPT code set will not be eligible for reimbursement.", "page 3"),
        "documentation_required": fv("Document as for an in-person visit and record that the visit was by audio-video.", S,
                                     "should be documented to the same extent as an in-person visit", "page 5"),
        "bundling_rule": fv("A virtual check-in tied to an E/M in the prior 7 days, or leading to one within 24 hours, is bundled into that visit.", S,
                            "the service is considered bundled into that in-person service", "page 5"),
        "home_as_originating_site": fv("yes", S, "UnitedHealthcare recognizes home as an Originating Site for Telehealth services (no Telepresenter)", "page 3"),
        "mental_health_in_person_visit_required": fv(status=N),
    }),
    "pay_telehealth|Aetna|payment": dict(fields={
        "plan_type": fv("commercial", S, "Telemedicine for Commercial Plans", "page 3"),
        "policy_number": fv(status=N), "effective_date": fv(status=N),
        "last_review_date": fv("2021-06", S, "Last Review: June, 2021", "page 1"),
        "next_review_date": fv("2022-06", S, "Next Review June, 2022", "page 1"),
        "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
        "telehealth_modifiers": fv(["GT", "95", "FR", "FQ", "93", "GQ", "G0"], S, "Modifiers GT, 95, FR", "page 3"),
        "telehealth_modifier_required": fv("yes", S, "When a provider reports modifier GT or 95, it certifies the patient received services via an audiovisual telecommunications system.", "page 3"),
        "place_of_service_codes": fv(status=N),
        "audio_only_payable": fv("no", S, "We don't pay for Synchronous Telemedicine Service Rendered Via Telephone or Other Real-Time Interactive Audio-Only Telecommunications System", "page 3"),
        "asynchronous_payable": fv("no", S, "We don't pay for asynchronous telemedicine services.", "page 3"),
        "originating_site_fee_payable": fv("no", S, "Charges for telehealth services or transmission fees aren't eligible for payment.", "page 4"),
        "payment_effect": fv("Audio-only, asynchronous services and transmission fees are not paid; they are treated as incidental to the E/M visit.", S,
                             "These services are incidental to the charges associated with the evaluation and management of the patient.", "page 4"),
        "documentation_required": fv(status=N),
        "bundling_rule": fv("Asynchronous services are incidental to the overall episode of care.", S,
                            "These services are considered incidental to the overall episode of care for the member.", "page 3"),
        "home_as_originating_site": fv(status=N),
        "mental_health_in_person_visit_required": fv(status=N),
    }),
    # Medicare baseline: federal regulations, hand-saved from eCFR by the team
    "pay_telehealth|Medicare|baseline": dict(fields={
        "plan_type": fv("medicare_ffs", S, "Medicare Part B pays for covered telehealth services included on the telehealth list", "410.78"),
        "policy_number": fv("42 CFR 410.78", S, "42 CFR 410.78", "Title 42"),
        "effective_date": fv(status=N), "last_review_date": fv(status=N), "next_review_date": fv(status=N),
        "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
        "telehealth_modifiers": fv(["93", "FQ"], S, "The following modifiers must be appended to a claim for telehealth services furnished using two-way, real-time audio-only communication technology", "410.78"),
        "telehealth_modifier_required": fv("only_for_audio_only", S, "The following modifiers must be appended to a claim for telehealth services furnished using two-way, real-time audio-only communication technology", "410.78"),
        "place_of_service_codes": fv(status=N),
        "audio_only_payable": fv("conditional", S, "Interactive telecommunications system may also include two-way, real-time audio-only communication technology for any telehealth service furnished to a patient in their home", "410.78"),
        "asynchronous_payable": fv("demo_only", S, "For Federal telemedicine demonstration programs conducted in Alaska or Hawaii only, Medicare payment is permitted for telehealth when asynchronous store and forward technologies", "410.78"),
        "home_as_originating_site": fv("limited", S, "The home of an individual (only for purposes of treatment of a substance use disorder or a co-occurring mental health disorder", "410.78"),
        "mental_health_in_person_visit_required": fv("yes_within_6_months", S, "within 6 months prior to the initial telehealth service and within 6 months of any subsequent telehealth service.", "410.78"),
        "payment_effect": fv("Home mental-health telehealth is not paid unless there was an in-person visit within the prior 6 months.", S,
                             "Payment will not be made for a telehealth service furnished under this paragraph unless the physician or practitioner has furnished an item or service in person", "410.78"),
        "documentation_required": fv("If the annual in-person visit is skipped, the reason must be documented in the medical record.", S,
                                     "the practitioner documents the reason(s) for this decision in the patient's medical record", "410.78"),
        "originating_site_fee_payable": fv(status=N),
    }),
    "pay_telehealth|Medicare|baseline_fee": dict(fields={
        "plan_type": fv("medicare_ffs", S, "The Medicare payment amount for telehealth services described under", "414.65"),
        "policy_number": fv("42 CFR 414.65", S, "42 CFR 414.65", "Title 42"),
        "effective_date": fv(status=N), "last_review_date": fv(status=N), "next_review_date": fv(status=N),
        "originating_site_fee_payable": fv("conditional", S, "No originating site facility fee payment is made to an originating site described in", "414.65"),
        "bundling_rule": fv("Only the originating site may bill the facility fee; the distant-site practitioner may not.", S,
                            "The distant site physician or practitioner may not bill for or receive payment for facility fees associated with the professional service", "414.65"),
    }),
    "pay_rebundling|UnitedHealthcare|payment": dict(fields={
        "plan_type": fv("commercial", S, "This Reimbursement Policy applies to all UnitedHealthcare Commercial benefit plans.", "page 2"),
        "policy_number": fv("2026R0056A", S, "Policy Number 2026R0056A", "page 1"),
        "effective_date": fv(status=N), "last_review_date": fv(status=N), "next_review_date": fv(status=N),
        "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
        "bundling_rule": fv("Codes that are incidental, mutually exclusive, transferred or unbundled are not paid separately unless an appropriate modifier is reported.", S,
                            "UnitedHealthcare will not reimburse services determined to be Incidental, Mutually Exclusive, Transferred, or Unbundled to a more comprehensive service unless the codes are reported with an appropriate modifier.", "page 2"),
        "bypass_modifiers": fv(["25", "50", "57", "58", "59", "78", "79", "91", "E1", "E2", "E3", "E4", "LC", "LD", "LM", "LT", "RC", "RI", "RT",
                                "TA", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "FA", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9",
                                "XE", "XP", "XS", "XU"], S, "UnitedHealthcare recognizes the following designated modifiers under this reimbursement policy:", "page 2"),
        "edit_sources": fv("CPT, CMS NCCI edits, CMS policy, specialty societies", S, "CMS National Correct Coding Initiative (CCI) edits", "page 2"),
        "edit_update_frequency": fv("quarterly", S, "Rebundling edits are updated quarterly.", "page 4"),
        "modifier_25_rule": fv("Only for a significant, separately identifiable E/M service; E/M is included in many medicine-section codes.", S,
                               "Modifier 25 should only be used to report a significant and separately identifiable E/M service", "page 5"),
        "lab_modifier_76_payable": fv("no", S, "Separate consideration for reimbursement will not be given to laboratory codes reported with modifier 76.", "page 3"),
        "informational_modifier_rule": fv("LT/RT are informational and do not bypass bundling.", S,
                                          "LT is an informational modifier and does not distinguish a distinct and separate anatomic location.", "page 4"),
        "payment_effect": fv("For mutually exclusive pairs only one service is allowed.", S,
                             "is considered submitted in error and only one of the services is allowed", "page 3"),
        "documentation_required": fv(status=N),
        "overpayment_notice_months": fv(status=N),
    }),
    "pay_rebundling|Aetna|payment": dict(fields={
        "plan_type": fv(status=R),   # the manual covers commercial and Medicare plans; no single scope statement
        "policy_number": fv(status=N), "effective_date": fv(status=N), "last_review_date": fv(status=N),
        "next_review_date": fv(status=N), "vendor_deferral": fv(status=N),
        "bundling_rule": fv("Services that are part of, incidental to or inclusive of the primary procedure are rebundled to the primary code.", S,
                            "We rebundle claims to the primary procedure codes for those services considered part of, incidental to, or inclusive of the primary procedure.", "page 27"),
        "bypass_modifiers": fv(status=N),
        "edit_sources": fv("Commercial claim-editing software based on Medicare and/or other industry standards", S,
                           "This logic is based on Medicare and/or other industry standards.", "page 27"),
        "edit_update_frequency": fv("as_published", S, "As changes to coding are published by nationally recognized coding entities, we will update our internal systems", "page 27"),
        "modifier_25_rule": fv(status=N),
        "lab_modifier_76_payable": fv(status=N),
        "informational_modifier_rule": fv(status=N),
        "payment_effect": fv("Adjusts duplicate, mutually exclusive, gender-mismatched and age-mismatched procedures; itemized-bill reviews look for unbundled charges.", S,
                             "Gender and procedure mismatches", "page 27"),
        "documentation_required": fv("Itemized bills are compared with payment policies and Clinical Policy Bulletins.", S,
                                     "redundant/unbundled charges", "page 36"),
        "overpayment_notice_months": fv(24, S, "Aetna will notify the provider of overpayment typically within 24 months of the original payment", "page 28"),
    }),
}

if __name__ == "__main__":
    write_runs(RUNS)
