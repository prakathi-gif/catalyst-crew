"""The fields we extract and label. Extraction, labeling and scoring all use
these definitions, so they cannot drift apart.

kind:
  fixed     scored by exact match after normalisation
  set       scored as sets (precision / recall over items)
  judgment  scored by human judgment (criteria text)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    key: str
    kind: str
    question: str
    allowed: tuple[str, ...] = ()
    fmt: str = ""


COMMON = [
    Field("plan_type", "fixed", "Which plan type does the document say it applies to?",
          ("commercial", "medicare_advantage", "medicaid", "not_stated")),
    Field("policy_number", "fixed", "Policy number exactly as printed", fmt="e.g. 2099T0001AA or 0157"),
    Field("effective_date", "fixed", "Effective date of this version", fmt="YYYY-MM-DD"),
    Field("last_review_date", "fixed", "Last review date (if printed separately)", fmt="YYYY-MM-DD"),
    Field("next_review_date", "fixed", "Next review date", fmt="YYYY-MM-DD"),
    Field("vendor_deferral", "fixed", "Does the policy hand its main criteria to a vendor tool?",
          ("none", "InterQual", "MCG", "eviCore", "other")),
    Field("prior_authorization", "fixed", "Does THIS document say prior authorization is required?",
          ("required", "not_required", "not_stated")),
    Field("procedure_codes", "set", "All CPT/HCPCS codes listed in the document's code tables",
          fmt="comma separated, e.g. 99999, 0000T"),
    Field("diagnosis_codes", "set", "All ICD-10 codes listed in the document's code tables",
          fmt="comma separated, as printed; ranges as printed, e.g. E66.01, Z68.35-Z68.45"),
]

TOPIC_FIELDS: dict[str, list[Field]] = {
    "bariatric_surgery": [
        Field("adult_min_age", "fixed", "Minimum age for ADULT bariatric surgery", fmt="number, e.g. 18"),
        Field("adult_bmi_alone", "fixed", "Adult BMI threshold WITHOUT a comorbidity", fmt="number, e.g. 40"),
        Field("adult_bmi_with_comorbidity", "fixed", "Adult BMI threshold WITH a comorbidity", fmt="number, e.g. 35"),
        Field("adolescent_coverage", "fixed", "Is surgery for adolescents covered under criteria?",
              ("covered", "not_covered", "not_stated")),
        Field("weight_loss_program_required", "fixed", "Is a prior supervised weight-loss program required?",
              ("yes", "no", "not_stated")),
        Field("covered_procedures", "judgment", "Which bariatric procedures are covered (list in your own words)"),
        Field("excluded_procedures", "judgment", "Which procedures are not covered / unproven (own words)"),
    ],
    "pay_telehealth": [
        Field("telehealth_modifiers", "set", "Modifiers the policy names for telehealth claims", fmt="e.g. 95, GT, 93"),
        Field("place_of_service_codes", "set", "Place-of-service codes named for telehealth", fmt="e.g. 02, 10"),
        Field("audio_only_payable", "fixed", "Are audio-only services payable (for any listed codes)?",
              ("yes", "no", "not_stated")),
        Field("payment_effect", "judgment", "What happens to payment when rules are not met (own words)"),
        Field("documentation_required", "judgment", "Documentation the policy requires (own words)"),
    ],
}


def fields_for(topic: str) -> list[Field]:
    return COMMON + TOPIC_FIELDS.get(topic, [])
