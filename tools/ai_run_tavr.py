"""AI extraction run B for transcatheter aortic valve replacement (4 documents).

Produced by Claude Opus 5.5 in a Claude Code session on 2026-12-23,
following the frozen prompt prompts/extract_v1.md, by reading the stored
text of each document. Saved as cached provider responses in
results/ai_runs/. Every quote is re-checked by verify.py; confidence is
computed by code. Service names are our own words.

    python tools/ai_run_tavr.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_run_bariatric import N, S, fv, ind, write_runs  # noqa: E402

AET_MN = "Medical Necessity > Transcatheter aortic valve implantation (TAVI)"
AET_EIU = "Experimental, Investigational, or Unproven"
MCR = "field: indications_limitations"

RUNS = {
    "transcatheter_aortic_valve|UnitedHealthcare|policy": dict(
        fields={
            "plan_type": fv("commercial", S, "This Medical Policy applies to UnitedHealthcare Commercial benefit plans.", "page 1"),
            "policy_number": fv("2026T0557FF", S, "Policy Number: 2026T0557FF", "page 1"),
            "effective_date": fv("2026-07-01", S, "Effective Date: July 1, 2026", "page 1"),
            "last_review_date": fv(status=N), "next_review_date": fv(status=N),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "symptoms_required": fv("yes", S, "Individual is symptomatic [New York Heart Association (NYHA) class II or greater] and symptoms are due to aortic", "page 1"),
            "min_ejection_fraction_pct": fv(status=N),
            "heart_team_evaluation_required": fv("yes", S, "An interventional cardiologist and an experienced cardiothoracic surgeon have determined that the procedure is", "page 1"),
            "in_person_operator_evaluation_required": fv(status=N),
            "facility_volume_requirement": fv("yes", S, "Volume requirements consistent with the Centers for Medicare and Medicaid Services", "page 2"),
        },
        indications=[
            ind("tavr_symptomatic_severe_aortic_stenosis", "covered", "Transcatheter aortic heart valve replacement is proven and medically necessary when performed according to", "page 1"),
            ind("tavr_valve_in_valve_aortic", "covered", "Transcatheter valve-in-valve replacement within a failed bioprosthetic aortic valve is proven and medically", "page 2"),
            ind("tavr_cerebral_embolic_protection", "unproven", "Cerebral protection devices (e.g., SENTINEL", "page 3"),
        ]),
    "transcatheter_aortic_valve|Aetna|policy": dict(
        fields={
            "plan_type": fv(status=N),
            "policy_number": fv("0826", S, "Number: 0826", "policy header"),
            "effective_date": fv("2012-01-13", S, "Effective: 01/13/2012", "policy header"),
            "last_review_date": fv("2026-10-28", S, "Last Review 10/28/2026", "policy header"),
            "next_review_date": fv("2027-09-23", S, "Next Review: 09/23/2027", "policy header"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "symptoms_required": fv("yes", S, "for persons with severe symptomatic calcified native aortic valve stenosis", AET_MN),
            "min_ejection_fraction_pct": fv(20, S, "with an ejection fraction greater than 20%", AET_MN),
            "heart_team_evaluation_required": fv(status=N),
            "in_person_operator_evaluation_required": fv(status=N),
            "facility_volume_requirement": fv(status=N),
        },
        indications=[
            ind("tavr_symptomatic_severe_aortic_stenosis", "covered", "for persons with severe symptomatic calcified native aortic valve stenosis without severe aortic insufficiency", AET_MN),
            ind("tavr_valve_in_valve_aortic", "covered", "for valve-in-valve replacement for persons with a degenerated bioprosthetic aortic valve", AET_MN),
            ind("tavr_bicuspid_aortic_stenosis", "unproven", "and for all other indications (e.g., bicuspid aortic stenosis, native aortic valve regurgitation, and porcelain aorta)", AET_EIU),
            ind("tavr_native_aortic_regurgitation", "unproven", "and for all other indications (e.g., bicuspid aortic stenosis, native aortic valve regurgitation, and porcelain aorta)", AET_EIU),
            ind("tavr_cerebral_embolic_protection", "unproven", "Use of embolic protection devices during TAVI;", AET_EIU),
        ]),
    "transcatheter_aortic_valve|Cigna|policy": dict(
        fields={
            "plan_type": fv("commercial", S, "The following Coverage Policy applies to health benefit plans administered by Cigna Companies.", "page 1"),
            "policy_number": fv("0501", S, "Coverage Policy Number .. 0501", "page 1"),
            "effective_date": fv("2025-12-15", S, "Effective Date .. 12/15/2025", "page 1"),
            "last_review_date": fv(status=N),
            "next_review_date": fv("2026-11-15", S, "Next Review Date .. 11/15/2026", "page 1"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "symptoms_required": fv("yes", S, "severe symptomatic calcified native aortic valve stenosis", "page 2"),
            "min_ejection_fraction_pct": fv(20, S, "ejection fraction > 20%", "page 2"),
            "heart_team_evaluation_required": fv("yes", S, "documentation of a heart team discussion including a cardiac surgeon, interventional", "page 2"),
            "in_person_operator_evaluation_required": fv(status=N),
            "facility_volume_requirement": fv(status=N),
        },
        indications=[
            ind("tavr_symptomatic_severe_aortic_stenosis", "covered", "is considered medically necessary when ALL of the following criteria are met", "page 2"),
            ind("tavr_valve_in_valve_aortic", "covered", "Valve-in-valve transcatheter aortic valve implantation using a U.S. Food and Drug", "page 2"),
        ]),
    "transcatheter_aortic_valve|Medicare|baseline": dict(
        fields={
            "plan_type": fv("medicare_ffs", S, "TAVR is covered for the treatment of Medicare beneficiaries with:", MCR),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "symptoms_required": fv("no", S, "Asymptomatic severe AS under coverage with evidence development (CED)", MCR),
            "min_ejection_fraction_pct": fv(status=N),
            "heart_team_evaluation_required": fv("yes", S, "An initial evaluation by the heart team", MCR),
            "in_person_operator_evaluation_required": fv("yes", S, "An in-person evaluation by a heart team TAVR operator. This cannot be satisfied through a virtual encounter.", MCR),
            "facility_volume_requirement": fv("yes", S, "15 of which must be TAVR, every year", MCR),
        },
        indications=[
            ind("tavr_symptomatic_severe_aortic_stenosis", "covered", "Symptomatic severe AS under", MCR),
            ind("tavr_asymptomatic_severe_aortic_stenosis", "covered", "Asymptomatic severe AS under coverage with evidence development (CED)", MCR),
        ]),
}

if __name__ == "__main__":
    write_runs(RUNS)
