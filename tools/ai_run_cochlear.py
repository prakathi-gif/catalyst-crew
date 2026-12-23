"""AI extraction run B for cochlear implants (4 documents).

Produced by Claude Opus 5.5 in a Claude Code session on 2026-12-23,
following the frozen prompt prompts/extract_v1.md, by reading the stored
text of each document. Saved as cached provider responses in
results/ai_runs/. Every quote is re-checked by verify.py; confidence is
computed by code.

UnitedHealthcare hands its clinical criteria to InterQual: only that
deferral and UHC's own coverage statements are recorded, never InterQual
criteria.

    python tools/ai_run_cochlear.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_run_bariatric import N, S, fv, ind, write_runs  # noqa: E402

AET = "Medical Necessity > Cochlear Implant"
AET_H = "Hybrid Cochlear Implants"
MCR = "field: indications_limitations"

RUNS = {
    "cochlear_implants|UnitedHealthcare|policy": dict(
        fields={
            "plan_type": fv("commercial", S, "This Medical Policy applies to all UnitedHealthcare Commercial benefit plans.", "page 1"),
            "policy_number": fv("2026T0070II", S, "Policy Number: 2026T0070II", "page 1"),
            "effective_date": fv("2026-06-01", S, "Effective Date: June 1, 2026", "page 1"),
            "last_review_date": fv(status=N), "next_review_date": fv(status=N),
            "vendor_deferral": fv("InterQual", S, "For medical necessity clinical coverage criteria, refer to the InterQual", "page 1"),
            "prior_authorization": fv(status=N),
            "min_pta_db_adult": fv(status=N), "sentence_score_max_pct": fv(status=N),
            "hearing_aid_trial": fv(status=N),
            "pediatric_min_age_months": fv(6, S, "Sensorineural Hearing Loss in children ages 6 months or older", "page 1"),
        },
        indications=[
            ind("cochlear_bilateral_hearing_loss", "covered", "Non-hybrid cochlear implantation is proven and medically necessary under certain circumstances for bilateral", "page 1"),
            ind("cochlear_single_sided_or_asymmetric", "covered", "for single sided or asymmetric Sensorineural Hearing Loss in adults ages 18 and older", "page 1"),
            ind("cochlear_hybrid_implant", "covered", "Hybrid cochlear implantation is proven and medically necessary under certain circumstances for Sensorineural", "page 1"),
        ]),
    "cochlear_implants|Aetna|policy": dict(
        fields={
            "plan_type": fv(status=N),
            "policy_number": fv("0013", S, "Number: 0013", "policy header"),
            "effective_date": fv("1995-08-02", S, "Effective: 08/02/1995", "policy header"),
            "last_review_date": fv("2026-08-18", S, "Last Review 08/18/2026", "policy header"),
            "next_review_date": fv("2027-01-14", S, "Next Review: 01/14/2027", "policy header"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "min_pta_db_adult": fv(60, S, "Member has a pure-tone average (PTA) greater than or equal to 60 dB HL", AET),
            "sentence_score_max_pct": fv(60, S, "test scores of less than or equal to 60% correct in the best-aided listening condition", AET),
            "hearing_aid_trial": fv("30_days", S, "must have completed a hearing aid trial of at least 30 days with aids worn full time (8 hours per day)", AET),
            "pediatric_min_age_months": fv(status=N),
        },
        indications=[
            ind("cochlear_bilateral_hearing_loss", "covered", "Aetna considers uniaural (monaural) or binaural (bilateral) cochlear implantation a medically necessary prosthetic for adults aged 18 years and older", AET),
            ind("cochlear_single_sided_or_asymmetric", "covered", "Aetna considers uniaural (monaural) cochlear implantation medically necessary for individuals aged 1 year and older with single sided deafness (SSD) or asymmetric hearing loss (AHL)", AET),
            ind("cochlear_hybrid_implant", "covered", "Aetna considers FDA-approved hybrid cochlear implants (e.g., the Nucleus Hybrid L24 Cochlear Implant System) medically necessary for individuals 18 years of age and older", AET_H),
        ]),
    "cochlear_implants|Cigna|policy": dict(
        fields={
            "plan_type": fv(status=N),
            "policy_number": fv("0190", S, "Coverage Policy Number .. 0190", "page 1"),
            "effective_date": fv("2026-11-15", S, "Effective Date .. 11/15/2026", "page 1"),
            "last_review_date": fv(status=N),
            "next_review_date": fv("2027-11-15", S, "Next Review Date .. 11/15/2027", "page 1"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "min_pta_db_adult": fv(70, S, "Pure-tone average (PTA) of ≥70 decibels (dB) hearing loss (HL) in the ear(s) to be", "page 2"),
            "sentence_score_max_pct": fv(60, S, "Aided speech perception testing scores of ≤60% on open-set sentence", "page 2"),
            "hearing_aid_trial": fv("3_months", S, "Limited benefit from a three-month hearing aid trial", "page 2"),
            "pediatric_min_age_months": fv(status=N),
        },
        indications=[
            ind("cochlear_bilateral_hearing_loss", "covered", "A unilateral or bilateral traditional cochlear implant* is considered medically necessary in", "page 2"),
            ind("cochlear_single_sided_or_asymmetric", "covered", "for the treatment of bilateral or unilateral sensorineural hearing loss", "page 2"),
            ind("cochlear_hybrid_implant", "covered", "considered medically necessary for individuals 18 years of age or older who have", "page 3"),
            ind("cochlear_tinnitus_only", "not_covered", "is considered not medically necessary.", "page 2"),
        ]),
    "cochlear_implants|Medicare|baseline": dict(
        fields={
            "plan_type": fv("medicare_ffs", S, "deemed not eligible for Medicare coverage", MCR),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "min_pta_db_adult": fv(status=N),
            "sentence_score_max_pct": fv(60, S, "test scores of less than or equal to 60% correct in the best-aided listening condition", MCR),
            "hearing_aid_trial": fv(status=N),
            "pediatric_min_age_months": fv(status=N),
        },
        indications=[
            ind("cochlear_bilateral_hearing_loss", "covered", "cochlear implantation may be covered for treatment of bilateral pre- or post-linguistic, sensorineural, moderate-to-profound hearing loss", MCR),
            ind("cochlear_single_sided_or_asymmetric", "not_covered", "Medicare beneficiaries not meeting all of the coverage criteria for cochlear implantation listed in Section B are deemed not eligible for Medicare coverage", MCR),
        ]),
}

if __name__ == "__main__":
    write_runs(RUNS)
