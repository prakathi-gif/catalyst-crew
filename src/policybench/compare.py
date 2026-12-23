"""Normalization and the variation engine.

Normalization: values are compared only for the same topic (service) and the
same population. Adult and adolescent indications are never compared with
each other; each procedure is compared only with the same procedure.

Scoring (shown with its breakdown on every finding):
  score = 100 x size x payment_relevance x confidence
  size        how far apart the values are (numbers: relative gap; categories: 1.0)
  relevance   fixed weight per field: how directly it changes what is paid
  confidence  the lowest computed confidence among the stated sides
Conflicts (both sides state different things) are ranked separately from
gaps (one side does not state it; "not stated" is not "no").
Findings are leads for review, not accusations or proven overpayments.
"""
from __future__ import annotations

import datetime as dt
from itertools import combinations

RELEVANCE = {
    "indication": 1.0, "adult_bmi_alone": 0.9, "adult_bmi_with_comorbidity": 0.9,
    "hiatal_hernia_repair_separately_payable": 0.9, "adolescent_coverage": 0.8,
    "weight_loss_program_required": 0.7, "prior_failed_weight_loss_required": 0.6,
    "prior_authorization": 0.7, "vendor_deferral": 0.4, "adult_min_age": 0.6,
    "procedure_codes": 0.5, "diagnosis_codes": 0.3, "telehealth_modifiers": 0.8,
    "place_of_service_codes": 0.7, "next_review_date": 0.3,
    "telehealth_modifier_required": 0.8, "audio_only_payable": 1.0, "asynchronous_payable": 0.9,
    "originating_site_fee_payable": 0.9, "bypass_modifiers": 0.9, "edit_update_frequency": 0.4,
    "lab_modifier_76_payable": 0.7, "overpayment_notice_months": 0.6, "modifier_25_rule": 0.9,
    "informational_modifier_rule": 0.6, "bundling_rule": 0.7, "documentation_required": 0.6,
    "diabetic_wound_max_sessions": 0.8, "hearing_loss_start_window": 0.7,
    "home_as_originating_site": 0.8, "mental_health_in_person_visit_required": 0.8,
    "symptoms_required": 0.9, "min_ejection_fraction_pct": 0.7, "heart_team_evaluation_required": 0.6,
    "in_person_operator_evaluation_required": 0.6, "facility_volume_requirement": 0.6,
    "min_pta_db_adult": 0.8, "sentence_score_max_pct": 0.8, "hearing_aid_trial": 0.7, "pediatric_min_age_months": 0.7,
}
COMPARE_FIELDS = ["adult_bmi_alone", "adult_bmi_with_comorbidity", "adult_min_age", "adolescent_coverage",
                  "weight_loss_program_required", "prior_failed_weight_loss_required",
                  "hiatal_hernia_repair_separately_payable", "prior_authorization", "vendor_deferral",
                  "telehealth_modifiers", "place_of_service_codes",
                  # payment topics
                  "telehealth_modifier_required", "audio_only_payable", "asynchronous_payable",
                  "originating_site_fee_payable", "bypass_modifiers", "edit_update_frequency",
                  "lab_modifier_76_payable", "overpayment_notice_months",
                  "diabetic_wound_max_sessions", "hearing_loss_start_window",
                  "home_as_originating_site", "mental_health_in_person_visit_required",
                  "symptoms_required", "min_ejection_fraction_pct", "heart_team_evaluation_required",
                  "in_person_operator_evaluation_required", "facility_volume_requirement",
                  "min_pta_db_adult", "sentence_score_max_pct", "hearing_aid_trial", "pediatric_min_age_months",
                  "modifier_25_rule", "informational_modifier_rule", "bundling_rule", "documentation_required"]
# free-text fields: wording always differs, so only "stated vs not stated" gaps are reported
TEXT_FIELDS = {"modifier_25_rule", "informational_modifier_rule", "bundling_rule", "documentation_required"}

PROC_NAMES = {
    "sleeve_gastrectomy": "Sleeve gastrectomy", "gastric_bypass_rygb": "Roux-en-Y gastric bypass",
    "bpd_ds": "Biliopancreatic diversion / duodenal switch", "adjustable_gastric_band": "Adjustable gastric band",
    "vertical_banded_gastroplasty": "Vertical banded gastroplasty", "sadi_s": "Single-anastomosis duodenal switch (SADI-S)",
    "one_anastomosis_gastric_bypass": "One-anastomosis (mini) gastric bypass",
    "endoscopic_sleeve_gastroplasty": "Endoscopic sleeve gastroplasty", "intragastric_balloon": "Intragastric balloon",
    "transoral_outlet_reduction": "Transoral outlet reduction", "gastric_electrical_stimulation": "Gastric electrical stimulation",
    "vagus_nerve_blocking": "Vagus nerve blocking",
    "hbot_thermal_burns": "HBOT for thermal burns", "hbot_sudden_hearing_loss": "HBOT for sudden sensorineural hearing loss",
    "hbot_central_retinal_artery_occlusion": "HBOT for central retinal artery occlusion",
    "hbot_intracranial_abscess": "HBOT for intracranial abscess", "hbot_avascular_necrosis": "HBOT for avascular necrosis",
    "hbot_severe_anemia": "HBOT for severe blood-loss anemia", "hbot_diabetic_lower_extremity_wounds": "HBOT for diabetic lower-extremity wounds",
    "hbot_actinomycosis": "HBOT for actinomycosis", "hbot_topical_oxygen_wounds": "Topical oxygen for wounds",
    "tavr_symptomatic_severe_aortic_stenosis": "TAVR for symptomatic severe aortic stenosis",
    "tavr_asymptomatic_severe_aortic_stenosis": "TAVR for asymptomatic severe aortic stenosis",
    "tavr_valve_in_valve_aortic": "Aortic valve-in-valve TAVR", "tavr_bicuspid_aortic_stenosis": "TAVR for bicuspid aortic stenosis",
    "tavr_native_aortic_regurgitation": "TAVR for native aortic regurgitation",
    "tavr_cerebral_embolic_protection": "Cerebral embolic protection device during TAVR",
    "cochlear_bilateral_hearing_loss": "Cochlear implant for bilateral hearing loss",
    "cochlear_single_sided_or_asymmetric": "Cochlear implant for single-sided or asymmetric hearing loss",
    "cochlear_hybrid_implant": "Hybrid cochlear implant", "cochlear_tinnitus_only": "Cochlear implant for tinnitus without qualifying hearing loss",
}
FIELD_NAMES = {
    "adult_bmi_alone": "Adult BMI threshold without comorbidity",
    "adult_bmi_with_comorbidity": "Adult BMI threshold with comorbidity",
    "adult_min_age": "Minimum age for adult criteria", "adolescent_coverage": "Adolescent coverage",
    "weight_loss_program_required": "Structured weight-loss program required before surgery",
    "prior_failed_weight_loss_required": "Prior failed weight-loss attempt required",
    "hiatal_hernia_repair_separately_payable": "Concurrent hiatal hernia repair separately payable",
    "prior_authorization": "Prior authorization stated in the policy", "vendor_deferral": "Criteria handed to a vendor tool",
    "telehealth_modifiers": "Telehealth modifiers", "place_of_service_codes": "Telehealth place-of-service codes",
    "procedure_codes": "Procedure codes listed", "diagnosis_codes": "Diagnosis codes listed",
    "telehealth_modifier_required": "Telehealth modifier required for payment",
    "audio_only_payable": "Audio-only telehealth payable", "asynchronous_payable": "Asynchronous (store-and-forward) telehealth payable",
    "originating_site_fee_payable": "Originating-site / transmission fee (Q3014, T1014) payable",
    "bypass_modifiers": "Modifiers that can bypass bundling edits", "edit_update_frequency": "How often bundling edits are updated",
    "lab_modifier_76_payable": "Repeat lab billed with modifier 76 payable",
    "overpayment_notice_months": "Overpayment notice window (months)", "modifier_25_rule": "Modifier 25 rule",
    "informational_modifier_rule": "Informational modifiers (LT/RT) and bundling", "bundling_rule": "Bundling rule",
    "documentation_required": "Documentation required",
    "diabetic_wound_max_sessions": "Maximum HBOT sessions for diabetic wounds",
    "home_as_originating_site": "Patient home accepted as the telehealth originating site",
    "symptoms_required": "Symptoms required for TAVR (severe aortic stenosis)",
    "min_ejection_fraction_pct": "Minimum ejection fraction for TAVR (%)",
    "heart_team_evaluation_required": "Heart-team / surgeon evaluation required",
    "in_person_operator_evaluation_required": "In-person evaluation by the TAVR operator required",
    "facility_volume_requirement": "Operator / hospital volume requirement",
    "min_pta_db_adult": "Minimum hearing loss (pure-tone average, dB) for adult cochlear implant",
    "sentence_score_max_pct": "Maximum aided sentence-recognition score (%) to qualify",
    "hearing_aid_trial": "Hearing-aid trial required before cochlear implant",
    "pediatric_min_age_months": "Minimum age (months) for pediatric cochlear implant",
    "mental_health_in_person_visit_required": "In-person visit required for home mental-health telehealth",
    "hearing_loss_start_window": "Time after onset within which HBOT for sudden hearing loss must start",
}
COVERED = {"covered"}
NOT_PAID = {"not_covered", "unproven"}


def _short(q: str | None, n: int = 180) -> str | None:
    if not q:
        return None
    return q if len(q) <= n else q[: n - 1].rsplit(" ", 1)[0] + "…"


def _side(payer: str, rec: dict, fv: dict) -> dict:
    return {"payer": payer, "value": fv.get("value"), "status": fv.get("status"), "check": fv.get("check"),
            "quote": _short(fv.get("quote")), "location": fv.get("location"), "url": fv.get("source_url") or rec["url"],
            "source_id": rec["source_id"], "confidence": fv.get("confidence"),
            "confidence_parts": fv.get("confidence_parts")}


def _usable(fv: dict | None) -> bool:
    return bool(fv) and fv.get("check") != "rejected" and fv.get("status") in ("stated", "not_stated")


def _size(values: list) -> float:
    nums = []
    for v in values:
        try:
            nums.append(float(v))
        except (TypeError, ValueError):
            return 1.0
    hi, lo = max(nums), min(nums)
    return round(min(1.0, (hi - lo) / hi * 4), 3) if hi else 1.0  # a 25% gap counts as full size


def _finding(kind, topic, field, title, sides, size, why, audit) -> dict:
    stated = [s for s in sides if s["status"] == "stated"]
    conf = min((s["confidence"] or 0) for s in stated) if stated else 0.0
    rel = RELEVANCE.get(field, 0.5)
    return {"kind": kind, "topic": topic, "field": field, "title": title, "sides": sides,
            "why_it_matters": why, "audit_check": audit,
            "score": round(100 * size * rel * conf, 1),
            "score_breakdown": {"size": size, "payment_relevance": rel, "confidence": round(conf, 3)}}


WHY = {
    "adult_bmi_alone": "A lower BMI threshold lets more members qualify, so the same surgery can be payable under one policy and not another.",
    "adult_bmi_with_comorbidity": "A lower BMI threshold with a comorbidity widens who qualifies; claims approved under the looser rule may not meet the stricter one.",
    "weight_loss_program_required": "Documentation requirements are a frequent source of paid claims that lack support in the record.",
    "prior_failed_weight_loss_required": "A required prior weight-loss attempt must be documented; if it is missing, the claim may not meet the policy.",
    "hiatal_hernia_repair_separately_payable": "If one payer bundles a same-session hiatal hernia repair into the bariatric procedure, a separate payment for it may be an overpayment lead.",
    "adolescent_coverage": "Different age rules decide whether surgery for 11-17 year olds is payable.",
    "adult_min_age": "Age limits decide which criteria set applies.",
    "prior_authorization": "Where prior authorization is required, paid claims without an authorization on file are review leads.",
    "vendor_deferral": "When criteria sit in a vendor tool, the public policy cannot be audited directly.",
    "telehealth_modifiers": "Payers expect different telehealth modifiers; a claim coded for one payer's rules may be paid wrongly under another's.",
    "place_of_service_codes": "Place-of-service codes drive the facility vs non-facility rate for telehealth visits.",
    "telehealth_modifier_required": "If one payer pays only when GT/95 is appended and another treats modifiers as informational, the same claim can be paid under one rule and denied under the other.",
    "audio_only_payable": "Audio-only visits are payable under one policy and not under another, so paid audio-only claims (modifier 93 / FQ) are a direct overpayment lead at the payer that does not pay them.",
    "asynchronous_payable": "Store-and-forward services (modifier GQ) paid where the policy treats them as incidental would be overpayments.",
    "originating_site_fee_payable": "Originating-site and transmission fees (Q3014, T1014) are paid conditionally by one payer and never by another.",
    "bypass_modifiers": "Modifiers decide whether a bundled pair is paid twice; a payer with no published modifier list cannot be checked for modifier misuse.",
    "edit_update_frequency": "Edits that lag code-set updates let new unbundled pairs pay until the next update.",
    "lab_modifier_76_payable": "Repeat lab tests billed with modifier 76 are not paid separately by one payer.",
    "overpayment_notice_months": "The window for recovering an overpayment limits how far back an audit can reach.",
    "modifier_25_rule": "Modifier 25 on an E/M billed with a procedure is a classic overpayment area; a payer with no public rule is harder to audit.",
    "informational_modifier_rule": "Claims that bypass bundling with LT/RT alone should have been bundled.",
    "bundling_rule": "Bundling rules decide whether component codes are paid separately.",
    "documentation_required": "Documentation rules are what an auditor checks the record against.",
    "diabetic_wound_max_sessions": "A session cap is a unit limit: sessions paid beyond it are a lead.",
    "home_as_originating_site": "Home telehealth (POS 10) is payable without limits under one rule and only for listed purposes under another.",
    "symptoms_required": "Medicare covers TAVR for asymptomatic severe stenosis (in approved studies); commercial policies require symptoms, so paid asymptomatic TAVR is a commercial lead.",
    "min_ejection_fraction_pct": "TAVR with an ejection fraction of 20% or less does not meet the payers that set this floor.",
    "heart_team_evaluation_required": "A missing heart-team evaluation means the claim does not meet the criteria where it is required.",
    "in_person_operator_evaluation_required": "Medicare does not accept a virtual operator evaluation; commercial policies are silent.",
    "facility_volume_requirement": "TAVR at low-volume programs may not meet the volume criteria.",
    "min_pta_db_adult": "A 10 dB difference in the hearing-loss floor decides whether an adult implant meets the policy.",
    "sentence_score_max_pct": "The test-score ceiling decides who has limited benefit from hearing aids.",
    "hearing_aid_trial": "Implants done after a 30-day trial meet one payer and not the payer requiring 3 months.",
    "pediatric_min_age_months": "Implants in infants below the age floor are experimental under that policy.",
    "mental_health_in_person_visit_required": "Medicare pays home mental-health telehealth only after a recent in-person visit; a commercial payer that is silent may be paying claims Medicare would deny.",
    "hearing_loss_start_window": "HBOT started 4 weeks to 3 months after onset is payable under one policy and not the other."
}
AUDIT = {
    "adult_bmi_alone": "At the stricter payers ({strict_payers}, BMI {hi_v}+ without comorbidity), sample paid bariatric claims and check the documented BMI; claims approved with a BMI between {lo_v} and {hi_v} and no qualifying comorbidity are leads. At {loose_payers} the lower threshold ({lo_v}) is a policy difference to benchmark, not a claim error.",
    "adult_bmi_with_comorbidity": "At the stricter payers ({strict_payers}, BMI {hi_v}+ with comorbidity), check paid bariatric claims for a documented BMI below {hi_v}; those are leads. At {loose_payers} the lower threshold ({lo_v}) is a policy difference to benchmark, not a claim error.",
    "weight_loss_program_required": "For payers that require a program, check paid claims for program records (sessions, dates) in the file.",
    "prior_failed_weight_loss_required": "Check paid claims for documentation of a prior unsuccessful weight-loss attempt where the policy requires it.",
    "hiatal_hernia_repair_separately_payable": "Look for hiatal hernia repair billed on the same date as a bariatric procedure; under the bundling payer it should not be paid separately.",
    "adolescent_coverage": "Check paid bariatric claims for members under 18 against each payer's adolescent criteria.",
    "adult_min_age": "Check member age on paid claims against the age at which each policy's criteria start.",
    "prior_authorization": "Match paid claims to authorization records where the policy requires authorization.",
    "vendor_deferral": "Request the vendor criteria version used for paid claims before auditing.",
    "telehealth_modifiers": "Check telehealth claims for the modifier each payer requires; claims missing it, or using another payer's modifier, are review leads.",
    "place_of_service_codes": "Compare the POS on telehealth claims with each payer's rule and the rate paid.",
    "telehealth_modifier_required": "At the payer that requires GT/95, check paid telehealth claims without one of those modifiers.",
    "audio_only_payable": "At the payer that does not pay audio-only telehealth, pull paid claims carrying modifier 93 or FQ; each is a lead.",
    "asynchronous_payable": "At the payer that does not pay asynchronous telehealth, pull paid claims with modifier GQ.",
    "originating_site_fee_payable": "Pull paid Q3014 / T1014 lines: at the payer that never pays them each is a lead; at the conditional payer, check for Q3014 paid alongside a POS 10 distant-site claim.",
    "bypass_modifiers": "Pull bundled code pairs paid because of a modifier (59, XE/XP/XS/XU, 25) and check the record supports a distinct service.",
    "edit_update_frequency": "Check claims with newly added codes paid between a code-set release and the next edit update.",
    "lab_modifier_76_payable": "Pull repeat lab lines paid with modifier 76.",
    "overpayment_notice_months": "Set audit look-back periods within each payer's recovery window.",
    "modifier_25_rule": "Pull E/M + procedure pairs paid with modifier 25 on the same day and check for a separately identifiable visit.",
    "informational_modifier_rule": "Pull bundled pairs paid where only LT/RT distinguished them.",
    "bundling_rule": "Check component codes paid alongside their comprehensive code.",
    "documentation_required": "Check paid claims' records against the stated documentation rule.",
    "diabetic_wound_max_sessions": "Count HBOT sessions (99183 / G0277) per member and wound episode; episodes above the stated cap are leads.",
    "home_as_originating_site": "Pull POS 10 telehealth claims and compare each payer's home rule with the diagnosis on the claim.",
    "symptoms_required": "Pull paid TAVR claims (codes as listed in each policy) at payers that require symptoms and check the record for documented symptoms (NYHA class II or higher).",
    "min_ejection_fraction_pct": "Check paid TAVR claims against the documented ejection fraction where a floor is stated.",
    "heart_team_evaluation_required": "Check paid TAVR claims for a documented heart-team / surgeon evaluation.",
    "in_person_operator_evaluation_required": "Use as a benchmark: check whether the operator evaluation was in person.",
    "facility_volume_requirement": "Compare paid TAVR claims by facility with the stated volume requirement.",
    "min_pta_db_adult": "At the stricter payer, check paid adult implant claims for a documented PTA at or above its floor.",
    "sentence_score_max_pct": "Check paid implant claims for a documented aided sentence score at or below the ceiling.",
    "hearing_aid_trial": "At the payer requiring 3 months, check paid implant claims for a documented 3-month hearing-aid trial.",
    "pediatric_min_age_months": "Check paid pediatric implant claims for the age at implant.",
    "mental_health_in_person_visit_required": "For home mental-health telehealth claims, check for an in-person visit in the prior 6 months; use as a benchmark for commercial review.",
    "hearing_loss_start_window": "For HBOT claims with a sudden hearing loss diagnosis, compare the first session date with the onset date against each payer's window."
}


def field_findings(topic: str, recs: dict[str, dict], today: dt.date) -> list[dict]:
    out = []
    for field in COMPARE_FIELDS:
        sides = [_side(p, r, r["fields"][field]) for p, r in recs.items() if _usable(r["fields"].get(field))]
        stated = [s for s in sides if s["status"] == "stated"]
        if len(sides) < 2 or not stated:
            continue
        vals = {repr(sorted(v) if isinstance(v, list) else v) for v in (s["value"] for s in stated)}
        name = FIELD_NAMES.get(field, field)
        if len(vals) > 1 and field not in TEXT_FIELDS:
            size = _size([s["value"] for s in stated]) if all(not isinstance(s["value"], list) for s in stated) else 1.0
            nums = [(s["payer"], s["value"]) for s in stated if isinstance(s["value"], (int, float))]
            fmt = {}
            if nums:
                lo_v, hi_v = min(v for _, v in nums), max(v for _, v in nums)
                fmt = {"lo_v": lo_v, "hi_v": hi_v,
                       "strict_payers": ", ".join(p for p, v in nums if v == hi_v),
                       "loose_payers": ", ".join(p for p, v in nums if v == lo_v)}
            audit = AUDIT.get(field, "Review claims against both policies.")
            try:
                audit = audit.format(**fmt)
            except KeyError:
                audit = "Review paid claims against both policies and confirm which rule was applied."
            out.append(_finding("conflict", topic, field, f"{name}: payers differ", sides, size,
                                WHY.get(field, ""), audit))
        missing = [s for s in sides if s["status"] == "not_stated"]
        if missing and stated:
            out.append(_finding("gap", topic, field,
                                f"{name}: stated by {', '.join(s['payer'] for s in stated)}, not stated by "
                                f"{', '.join(s['payer'] for s in missing)}", sides, 0.5,
                                WHY.get(field, "") + " Not stated is not the same as no.",
                                "Confirm the silent payer's rule in its other documents (benefit plan, prior-authorization list) before treating this as a difference."))
    # freshness: past its own next-review date
    for p, r in recs.items():
        nr = r["fields"].get("next_review_date") or {}
        val = nr.get("value")
        if nr.get("status") == "stated" and val:
            d = dt.date.fromisoformat(val + "-01" if len(val) == 7 else val)
            if d < today:
                s = _side(p, r, nr)
                f = _finding("stale", topic, "next_review_date", f"{p} policy is past its own next-review date ({val})",
                             [s], 1.0, "A policy past its next-review date may no longer match the rules used to pay claims.",
                             "Confirm which version was in force on the claim dates before using this policy as an audit baseline.")
                out.append(f)
    return out


def indication_findings(topic: str, recs: dict[str, dict]) -> list[dict]:
    by = {}
    for p, r in recs.items():
        for ind in r["indications"]:
            d = ind["decision"]
            if d.get("check") == "rejected":
                continue
            by.setdefault((ind["procedure"], ind["population"]), {})[p] = (r, ind)
    out = []
    for (proc, pop), sides_map in by.items():
        sides = []
        for p, (r, ind) in sides_map.items():
            s = _side(p, r, ind["decision"]); s["codes"] = ind.get("codes", [])
            sides.append(s)
        decisions = {s["value"] for s in sides}
        name = f"{PROC_NAMES.get(proc, proc)} ({pop})"
        paid = [s for s in sides if s["value"] in COVERED]
        unpaid = [s for s in sides if s["value"] in NOT_PAID]
        if paid and unpaid:
            codes = sorted({c for s in sides for c in s.get("codes", [])})
            code_txt = (" (codes " + ", ".join(codes) + ")") if codes else ""
            commercial_unpaid = [s["payer"] for s in unpaid if s["payer"] != "Medicare"]
            if commercial_unpaid:
                audit = (f"Pull paid claims for this procedure{code_txt} under {', '.join(commercial_unpaid)}. "
                         f"Its policy does not cover it, so each paid claim is a lead to check for an approved "
                         f"exception or a coding issue.")
            else:
                audit = (f"Medicare does not cover this procedure, but {', '.join(s['payer'] for s in paid)} do. "
                         f"Compare claim volumes{code_txt} and confirm the commercial criteria were documented.")
            out.append(_finding(
                "conflict", topic, "indication", f"{name}: covered by {', '.join(s['payer'] for s in paid)}; "
                f"not covered or unproven at {', '.join(s['payer'] for s in unpaid)}", sides, 1.0,
                "The same procedure is payable under one policy and not under another.", audit))
        elif len(decisions) > 1:
            out.append(_finding("conflict", topic, "indication", f"{name}: decisions differ ({', '.join(sorted(decisions))})",
                                sides, 0.5, "Coverage is decided differently (e.g. left to local contractors).",
                                "Compare paid claims with the local contractor decision in force."))
        others = [p for p in recs if p not in sides_map and recs[p]["indications"]]
        if others and len(sides) >= 1:
            out.append(_finding("gap", topic, "indication",
                                f"{name}: decided by {', '.join(sides_map)}, not addressed by {', '.join(others)}",
                                sides, 0.5, "A procedure one payer decides on is not mentioned by another. Not stated is not the same as covered.",
                                "Check how the silent payer handled claims for this procedure (other policies, unlisted-code review)."))
    return out


def code_set_findings(topic: str, recs: dict[str, dict]) -> list[dict]:
    out = []
    # code lists are only compared for clinical policies: payment documents (manuals,
    # reimbursement policies) mention codes as examples, not as a coverage list
    items = [(p, r) for p, r in recs.items() if r.get("role", "policy") in ("policy", "baseline")
             and _usable(r["fields"].get("procedure_codes"))
             and r["fields"]["procedure_codes"]["status"] == "stated"]
    for (pa, ra), (pb, rb) in combinations(items, 2):
        a, b = set(ra["fields"]["procedure_codes"]["value"]), set(rb["fields"]["procedure_codes"]["value"])
        if not a or not b or a == b:
            continue
        jacc = 1 - len(a & b) / len(a | b)
        sides = [_side(pa, ra, ra["fields"]["procedure_codes"]), _side(pb, rb, rb["fields"]["procedure_codes"])]
        sides[0]["only_here"] = sorted(a - b)[:40]; sides[1]["only_here"] = sorted(b - a)[:40]
        out.append(_finding("gap", topic, "procedure_codes", f"Procedure code lists differ: {pa} vs {pb} "
                            f"({len(a - b)} only at {pa}, {len(b - a)} only at {pb})", sides, round(jacc, 3),
                            "Codes in one payer's table but not the other's may mean different billing expectations. "
                            "Listing a code does not by itself mean it is covered.",
                            "For codes listed by only one payer, check how the other payer's claims with those codes were adjudicated."))
    return out


def all_findings(records: dict[str, dict[str, dict]], today: dt.date) -> list[dict]:
    out = []
    for topic, recs in records.items():
        out += field_findings(topic, recs, today) + indication_findings(topic, recs) + code_set_findings(topic, recs)
    out.sort(key=lambda f: (f["kind"] != "conflict", -f["score"]))
    for i, f in enumerate(out, 1):
        f["id"] = f"F{i:03d}"
    return out
