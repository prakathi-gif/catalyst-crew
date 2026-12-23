"""AI extraction run B for bariatric surgery (4 documents).

Produced by Claude Opus 5.5 in a Claude Code session on 2026-12-23, following
prompts/extract_v1.md, by reading the stored text segments of each document
(the exact version fingerprinted in the database). It is saved as a cached
provider response in results/ai_runs/ so the pipeline and demo replay it
without any API key. Nothing here is trusted: every quote is re-checked
against the source by src/policybench/verify.py, and confidence is computed
by code. Codes are left to run A (rules) except codes printed in the
coverage tables next to a decision.

    python tools/ai_run_bariatric.py
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from policybench import db  # noqa: E402
from policybench.llm import AI_RUNS, _key, prompt_version  # noqa: E402
from policybench.records import Extraction, FieldValue, Indication  # noqa: E402

S, N, R = "stated", "not_stated", "needs_review"


def fv(value=None, status=S, quote=None, location=None):
    return FieldValue(value=value, status=status, quote=quote, location=location)


def ind(proc, decision, quote, loc, pop="adult", codes=()):
    return Indication(procedure=proc, population=pop, codes=list(codes),
                      decision=fv(decision, S, quote, loc))


RUNS = {
    "bariatric_surgery|UnitedHealthcare|policy": dict(
        fields={
            "plan_type": fv("commercial", S, "This Medical Policy applies to UnitedHealthcare Commercial benefit plans.", "page 1"),
            "policy_number": fv("2026T0362SS", S, "Policy Number: 2026T0362SS", "page 1"),
            "effective_date": fv("2026-12-01", S, "Effective Date: December 1, 2026", "page 1"),
            "last_review_date": fv(status=N), "next_review_date": fv(status=N),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "adult_min_age": fv(18, S, "In adults aged 18 years or older, bariatric surgery using one of the procedures identified above", "page 1"),
            "adult_bmi_alone": fv(40, S, "Body Mass Index (BMI) of ≥ 40 kg/m2", "page 1"),
            "adult_bmi_with_comorbidity": fv(35, S, "BMI of ≥ 35 to 39.9 kg/m2", "page 1"),
            "adolescent_coverage": fv("covered", S, "In adolescents aged 12 to 17 years, the bariatric surgical procedures identified above are proven and medically necessary", "page 2"),
            "weight_loss_program_required": fv(status=N),
            "prior_failed_weight_loss_required": fv(status=N),
        },
        indications=[
            ind("sleeve_gastrectomy", "covered", "Sleeve gastrectomy (vertical sleeve gastrectomy)", "page 1"),
            ind("gastric_bypass_rygb", "covered", "Gastric bypass (includes robotic-assisted gastric bypass)", "page 1"),
            ind("bpd_ds", "covered", "Biliopancreatic diversion/biliopancreatic diversion with duodenal switch", "page 1"),
            ind("adjustable_gastric_band", "covered", "Adjustable gastric banding (using open or laparoscopic approaches) for individuals ≥ 18 years of age", "page 1"),
            ind("sadi_s", "unproven", "Single-anastomosis duodenal switch (also known as duodenal switch with single anastomosis", "page 3"),
            ind("one_anastomosis_gastric_bypass", "unproven", "Mini-gastric bypass/laparoscopic mini-gastric bypass/one-anastomosis gastric bypass", "page 3"),
            ind("endoscopic_sleeve_gastroplasty", "unproven", "Endoscopic sleeve gastroplasty (includes OverStitch)", "page 3"),
            ind("intragastric_balloon", "unproven", "Intragastric balloon", "page 3"),
            ind("transoral_outlet_reduction", "unproven", "Transoral outlet reduction (TORe)", "page 3"),
            ind("gastric_electrical_stimulation", "unproven", "Gastric electrical stimulation with an implantable gastric stimulator", "page 3"),
            ind("vagus_nerve_blocking", "unproven", "Vagus nerve blocking (VBLOC", "page 3"),
        ]),
    "bariatric_surgery|Cigna|policy": dict(
        fields={
            "plan_type": fv("commercial", S, "The following Coverage Policy applies to health benefit plans administered by Cigna Companies.", "page 1"),
            "policy_number": fv("0051", S, "Medical Coverage Policy: 0051", "page 1"),
            "effective_date": fv("2026-07-15", S, "Effective Date .. 7/15/2026", "page 1"),
            "last_review_date": fv(status=N),
            "next_review_date": fv("2027-07-15", S, "Next Review Date .. 7/15/2027", "page 1"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "adult_min_age": fv(18, S, "Bariatric surgery for the treatment of obesity in an adult (age ≥ 18 years)", "page 2"),
            "adult_bmi_alone": fv(35, S, "BMI (Body Mass Index) ≥35 kg/m2 (class 2 obesity)", "page 3"),
            "adult_bmi_with_comorbidity": fv(30, S, "BMI (Body Mass Index) 30–34.9 kg/m2 (class 1 obesity)", "page 3"),
            "adolescent_coverage": fv("covered", S, "Bariatric surgery for the treatment of morbid obesity in an adolescent (age 11–17 years) is considered medically necessary", "page 6"),
            "weight_loss_program_required": fv(status=N),
            "prior_failed_weight_loss_required": fv("yes", S, "documentation of failure of weight loss by medical management", "page 3"),
        },
        indications=[
            ind("sleeve_gastrectomy", "covered", "Sleeve gastrectomy as a stand-alone or", "page 3", codes=["43843", "43775"]),
            ind("gastric_bypass_rygb", "covered", "Roux-en-Y gastric bypass (roux limb less than 150 cm)", "page 3", codes=["43846", "43644"]),
            ind("bpd_ds", "covered", "Biliopancreatic Diversion with Duodenal Switch (BPD/DS)", "page 3", codes=["43845"]),
            ind("adjustable_gastric_band", "covered", "Adjustable silicone gastric banding (e.g., LAP-", "page 3", codes=["43843", "43770"]),
            ind("vertical_banded_gastroplasty", "covered", "Vertical band gastroplasty", "page 3", codes=["43842", "43659"]),
            ind("sadi_s", "covered", "Single-anastomosis duodenal-ileal bypass with Sleeve gastrectomy (SADI-S)", "page 4", codes=["43999", "43659"]),
            ind("endoscopic_sleeve_gastroplasty", "covered", "Endoscopic sleeve gastroplasty 43889", "page 4", codes=["43889"]),
            ind("gastric_electrical_stimulation", "not_covered", "Gastric electrical stimulation (GES) or gastric pacing", "page 4", codes=["43881", "64590"]),
            ind("one_anastomosis_gastric_bypass", "unproven", "Mini-gastric bypass/ One Anastomosis Gastric Bypass", "page 4", codes=["43659", "43843"]),
            ind("intragastric_balloon", "unproven", "Intragastric balloon (e.g., Orbera", "page 4", codes=["43290", "43999", "0813T"]),
            ind("transoral_outlet_reduction", "unproven", "Transoral Outlet Reduction (TORe)", "page 4", codes=["43289", "43499", "C9785"]),
            ind("vagus_nerve_blocking", "unproven", "Vagus nerve blocking (e.g., Maestro", "page 5", codes=["64999"]),
            ind("sleeve_gastrectomy", "covered", "Bariatric surgery for the treatment of morbid obesity in an adolescent (age 11–17 years) is considered medically necessary using a covered procedure", "page 6", pop="adolescent"),
        ]),
    "bariatric_surgery|Aetna|policy": dict(
        fields={
            "plan_type": fv(status=N),
            "policy_number": fv("0157", S, "Number: 0157", "policy header"),
            "effective_date": fv("1997-03-16", S, "Effective: 03/16/1997", "policy header"),
            "last_review_date": fv("2026-07-21", S, "Last Review 07/21/2026", "policy header"),
            "next_review_date": fv("2027-02-11", S, "Next Review: 02/11/2027", "policy header"),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "adult_min_age": fv(18, S, "For adults aged 18 years or older, presence of persistent severe obesity", "Medical Necessity > Roux-en-Y"),
            "adult_bmi_alone": fv(40, S, "Body mass index (BMI) (see Appendix ) greater than or equal to 40 kg/m 2", "Medical Necessity > Roux-en-Y"),
            "adult_bmi_with_comorbidity": fv(35, S, "BMI greater than or equal to 35 kg/m 2 (or greater than or equal to 32.5 kg/m 2 for persons of Asian ancestry) measured prior to preoperative preparatory program in conjunction with any of the following severe co-morbidities", "Medical Necessity > Roux-en-Y"),
            "adolescent_coverage": fv("covered", S, "For adolescents who have completed bone growth (generally age of 13 in girls and age of 15 in boys), presence of obesity with BMI exceeding 40", "Medical Necessity > Roux-en-Y"),
            "weight_loss_program_required": fv("yes", S, "Member has participated in an intensive multicomponent behavioral intervention designed to help participants achieve or maintain weight loss", "Medical Necessity > Roux-en-Y"),
            "prior_failed_weight_loss_required": fv("yes", S, "Member has attempted weight loss in the past without successful long-term weight reduction", "Medical Necessity > Roux-en-Y"),
            "hiatal_hernia_repair_separately_payable": fv("no", S, "Concurrent hiatus hernia repair in bariatric surgery is considered incidental and not separately reimbursable.", "Medical Necessity > Roux-en-Y"),
        },
        indications=[
            ind("sleeve_gastrectomy", "covered", "open or laparoscopic sleeve gastrectomy", "Medical Necessity > Roux-en-Y"),
            ind("gastric_bypass_rygb", "covered", "Open or laparoscopic short or long-limb Roux-en-Y gastric bypass (RYGB)", "Medical Necessity > Roux-en-Y"),
            ind("bpd_ds", "covered", "open or laparoscopic biliopancreatic diversion (BPD) with or without duodenal switch (DS)", "Medical Necessity > Roux-en-Y"),
            ind("adjustable_gastric_band", "covered", "laparoscopic adjustable silicone gastric banding (LASGB)", "Medical Necessity > Roux-en-Y"),
            ind("sadi_s", "covered", "open or laparoscopic single anastomosis duodenal-ileal switch (SADI-S)", "Medical Necessity > Roux-en-Y"),
            ind("vertical_banded_gastroplasty", "covered", "Open or laparoscopic vertical banded gastroplasty (VBG) is considered medically necessary for members who meet the selection criteria for obesity surgery and who are at increased risk", "Vertical Banded Gastroplasty"),
            ind("intragastric_balloon", "unproven", "Intragastric balloon (e.g., the Obalon Balloon System", "Experimental, Investigational, or Unproven"),
            ind("transoral_outlet_reduction", "unproven", "Endoscopic outlet reduction (transoral outlet reduction (TORe)) for treatment of weight gain after Roux-en-Y gastric bypass", "Experimental, Investigational, or Unproven"),
            ind("sleeve_gastrectomy", "covered", "For adolescents who have completed bone growth (generally age of 13 in girls and age of 15 in boys), presence of obesity with BMI exceeding 40", "Medical Necessity > Roux-en-Y", pop="adolescent"),
        ]),
    "bariatric_surgery|Medicare|baseline": dict(
        fields={
            "plan_type": fv("medicare_ffs", S, "covered for Medicare beneficiaries", "field: indications_limitations"),
            "policy_number": fv("NCD 100.1 v5", S, "Bariatric Surgery for Treatment of Co-Morbid Conditions Related to Morbid Obesity", "field: title"),
            "effective_date": fv("2013-09-24", S, "Effective for dates of service on and after September 24, 2013, facilities are no longer required to be certified.", "field: indications_limitations"),
            "last_review_date": fv(status=N), "next_review_date": fv(status=N),
            "vendor_deferral": fv(status=N), "prior_authorization": fv(status=N),
            "adult_min_age": fv(status=N),
            "adult_bmi_alone": fv("not_covered", S, "Treatments for obesity alone remain non-covered.", "field: indications_limitations"),
            "adult_bmi_with_comorbidity": fv(35, S, "have a body-mass index ≥ 35, have at least one co-morbidity related to obesity", "field: indications_limitations"),
            "adolescent_coverage": fv(status=N),
            "weight_loss_program_required": fv(status=N),
            "prior_failed_weight_loss_required": fv("yes", S, "have been previously unsuccessful with medical treatment for obesity", "field: indications_limitations"),
        },
        indications=[
            ind("gastric_bypass_rygb", "covered", "Open and laparoscopic Roux-en-Y gastric bypass (RYGBP)", "field: indications_limitations"),
            ind("bpd_ds", "covered", "open and laparoscopic Biliopancreatic Diversion with Duodenal Switch (BPD/DS)", "field: indications_limitations"),
            ind("adjustable_gastric_band", "covered", "laparoscopic adjustable gastric banding (LAGB) are covered", "field: indications_limitations"),
            ind("sleeve_gastrectomy", "local_discretion", "may determine coverage of stand-alone laparoscopic sleeve gastrectomy (LSG)", "field: indications_limitations"),
            ind("vertical_banded_gastroplasty", "not_covered", "Open and laparoscopic vertical banded gastroplasty;", "field: indications_limitations"),
            ind("intragastric_balloon", "not_covered", "Gastric balloon for treatment of obesity.", "field: indications_limitations"),
        ]),
}


def write_runs(runs: dict) -> None:
    con = db.connect()
    AI_RUNS.mkdir(parents=True, exist_ok=True)
    for sid, run in runs.items():
        row = con.execute("SELECT sha256 FROM versions WHERE source_id=? AND is_current=1", (sid,)).fetchone()
        ex = Extraction(source_id=sid, sha256=row["sha256"], extractor="ai-claude-opus-5.5-session-v1",
                        prompt_version=prompt_version(), fields=run["fields"], indications=run.get("indications", []))
        (AI_RUNS / f"{_key(sid)}.json").write_text(ex.model_dump_json(indent=2), encoding="utf-8")
        print("wrote", sid)


if __name__ == "__main__":
    write_runs(RUNS)