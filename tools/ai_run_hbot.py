"""AI extraction run B for hyperbaric oxygen therapy (4 documents).

Produced by Claude Opus 5.5 in a Claude Code session on 2026-12-23,
following the frozen prompt prompts/extract_v1.md, by reading the stored
text of each document. Saved as cached provider responses in
results/ai_runs/. Every quote is re-checked by verify.py; confidence is
computed by code. Conditions are named in our own words.

Where a policy lists covered conditions and then says all other
indications are not covered / unproven, a condition missing from its list
is recorded with that catch-all sentence as the quote.

    python tools/ai_run_hbot.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_run_bariatric import N, S, fv, write_runs  # noqa: E402
from policybench.records import Indication  # noqa: E402


def cond(name, decision, quote, loc):
    return Indication(procedure=name, population="all", decision=fv(decision, S, quote, loc))


UHC_OTHER = ("Hyperbaric Oxygen Therapy is unproven and not medically necessary due to insufficient evidence of efficacy for "
             "treating and managing all other indications not listed as medically necessary.")
MCR_OTHER = "All other indications not specified under §270.4(A) are not covered under the Medicare program."
MCR_LOC = "field: indications_limitations"

RUNS = {
    "hyperbaric_oxygen|UnitedHealthcare|policy": dict(
        fields={
            "plan_type": fv("commercial", S, "This Medical Policy applies to UnitedHealthcare Commercial benefit plans.", "page 1"),
            "policy_number": fv("2026T0632J", S, "Policy Number: 2026T0632J", "page 1"),
            "effective_date": fv("2026-05-01", S, "Effective Date: May 1, 2026", "page 1"),
            "last_review_date": fv(status=N), "next_review_date": fv(status=N),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "diabetic_wound_max_sessions": fv(status=N),
            "hearing_loss_start_window": fv(status=N),
        },
        indications=[
            cond("hbot_thermal_burns", "covered", "Thermal burns, second or third degree", "page 1"),
            cond("hbot_sudden_hearing_loss", "covered", "Idiopathic sudden sensorineural hearing loss", "page 1"),
            cond("hbot_central_retinal_artery_occlusion", "covered", "Central retinal artery occlusion", "page 1"),
            cond("hbot_intracranial_abscess", "covered", "Intracranial abscess", "page 1"),
            cond("hbot_avascular_necrosis", "covered", "Avascular necrosis (aseptic osteonecrosis)", "page 1"),
            cond("hbot_severe_anemia", "covered", "Anemia, severe, when transfusion is refused, delayed, or unavailable", "page 1"),
            cond("hbot_diabetic_lower_extremity_wounds", "covered", "Diabetic lower extremity wounds", "page 1"),
            cond("hbot_actinomycosis", "unproven", UHC_OTHER, "page 2"),
            cond("hbot_topical_oxygen_wounds", "unproven", "Topical Oxygen Therapy is unproven and not medically necessary for the treatment of wounds or ulcers", "page 2"),
        ]),
    "hyperbaric_oxygen|Aetna|policy": dict(
        fields={
            "plan_type": fv(status=N),
            "policy_number": fv("0172", S, "Number: 0172", "policy header"),
            "effective_date": fv("1997-08-27", S, "Effective: 08/27/1997", "policy header"),
            "last_review_date": fv("2026-04-21", S, "Last Review 04/21/2026", "policy header"),
            "next_review_date": fv("2027-02-11", S, "Next Review: 02/11/2027", "policy header"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "diabetic_wound_max_sessions": fv(60, S, "no more than 60 sessions are usually considered medically necessary", "Medical Necessity"),
            "hearing_loss_start_window": fv("3_months", S, "HBOT is initiated within 3 months after onset (up to 20 sessions)", "Medical Necessity"),
        },
        indications=[
            cond("hbot_thermal_burns", "covered", "Acute thermal burns (twice daily for up to 30 sessions)", "Medical Necessity"),
            cond("hbot_sudden_hearing_loss", "covered", "Idiopathic sudden sensorineural hearing loss (SSHL) - SSHL greater than 30 dB", "Medical Necessity"),
            cond("hbot_central_retinal_artery_occlusion", "covered", "Central retinal artery occlusion (CRAO), acute treatment", "Medical Necessity"),
            cond("hbot_intracranial_abscess", "covered", "Intracranial abscess (includes cerebral abscess, subdural empyema, and epidural empyema)", "Medical Necessity"),
            cond("hbot_avascular_necrosis", "covered", "Avascular necrosis - Treatment schemes vary according to disease stage", "Medical Necessity"),
            cond("hbot_severe_anemia", "covered", "Severe blood loss anemia only when there is overwhelming blood loss and transfusion is impossible", "Medical Necessity"),
            cond("hbot_diabetic_lower_extremity_wounds", "covered", "Diabetic lower extremity wounds, selected individuals;", "Medical Necessity"),
            cond("hbot_actinomycosis", "unproven", "Actinomycosis and other mycoses", "Experimental, Investigational, or Unproven"),
        ]),
    "hyperbaric_oxygen|Cigna|policy": dict(
        fields={
            "plan_type": fv(status=N),
            "policy_number": fv("0053", S, "Coverage Policy Number .. 0053", "page 1"),
            "effective_date": fv("2026-05-15", S, "Effective Date .. 5/15/2026", "page 1"),
            "last_review_date": fv(status=N),
            "next_review_date": fv("2027-05-15", S, "Next Review Date .. 5/15/2027", "page 1"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "diabetic_wound_max_sessions": fv(status=N),
            "hearing_loss_start_window": fv("4_weeks", S, "idiopathic sudden sensorineural hearing loss (ISSHL) within four weeks of symptom onset", "page 2"),
        },
        indications=[
            cond("hbot_thermal_burns", "covered", "thermal burns, acute, requiring inpatient hospitalization", "page 3"),
            cond("hbot_sudden_hearing_loss", "covered", "idiopathic sudden sensorineural hearing loss (ISSHL) within four weeks of symptom onset", "page 2"),
            cond("hbot_central_retinal_artery_occlusion", "covered", "central retinal artery occlusion", "page 2"),
            cond("hbot_intracranial_abscess", "covered", "intracranial abscess", "page 2"),
            cond("hbot_avascular_necrosis", "covered", "avascular necrosis", "page 2"),
            cond("hbot_severe_anemia", "covered", "exceptional blood loss when transfusion is not an option", "page 2"),
            cond("hbot_diabetic_lower_extremity_wounds", "covered", "Wagner grade III or higher diabetic wounds/ulcers of the lower extremities that have failed standard wound therapy", "page 3"),
            cond("hbot_actinomycosis", "not_covered", "is considered not medically necessary for ANY of the following conditions: actinomycosis", "page 3"),
        ]),
    "hyperbaric_oxygen|Medicare|baseline": dict(
        fields={
            "plan_type": fv("medicare_ffs", S, "For purposes of coverage under Medicare", "field: item_service_description"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "diabetic_wound_max_sessions": fv(status=N),
            "hearing_loss_start_window": fv(status=N),
        },
        indications=[
            cond("hbot_thermal_burns", "not_covered", "Skin burns (thermal).", MCR_LOC),
            cond("hbot_severe_anemia", "not_covered", "Exceptional blood loss anemia.", MCR_LOC),
            cond("hbot_sudden_hearing_loss", "not_covered", MCR_OTHER, MCR_LOC),
            cond("hbot_central_retinal_artery_occlusion", "not_covered", MCR_OTHER, MCR_LOC),
            cond("hbot_intracranial_abscess", "not_covered", MCR_OTHER, MCR_LOC),
            cond("hbot_avascular_necrosis", "not_covered", MCR_OTHER, MCR_LOC),
            cond("hbot_diabetic_lower_extremity_wounds", "covered", "Diabetic wounds of the lower extremities in patients who meet the following three criteria:", MCR_LOC),
            cond("hbot_actinomycosis", "covered", "Actinomycosis, only as an adjunct to conventional therapy when the disease process is refractory to antibiotics and surgical treatment", MCR_LOC),
            cond("hbot_topical_oxygen_wounds", "local_discretion", "may determine coverage of topical application of oxygen for chronic non-healing wounds", MCR_LOC),
        ]),
}

if __name__ == "__main__":
    write_runs(RUNS)
