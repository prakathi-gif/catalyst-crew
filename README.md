# Policy Benchmarking Pipeline Across Top Payers

EXL Payment Integrity Hackathon, Problem 1. The pipeline turns public payer
policies (UnitedHealthcare, Aetna and Cigna, commercial plans only) and the
Medicare NCD baseline into structured, cited records. It then compares them
and ranks the differences as **leads for payment-integrity review**. A lead
is not an accusation and not a proven overpayment.

Demo video (2:22, captioned dashboard walkthrough):
[docs/PolicyBench_demo.mp4](docs/PolicyBench_demo.mp4). Deck:
[docs/PolicyBench_deck.pptx](docs/PolicyBench_deck.pptx).

## Quick demo (no network, no API key)

```
python -m venv .venv
.venv\Scripts\activate                 # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m streamlit run app/dashboard.py
```

The dashboard reads the saved results in `results/*.json`. Those files hold
our structured fields, short masked quotes, page or section locations, and
links to the official documents. They hold no full policy text.

## Full pipeline

```
python -m policybench run          # ingest + reference data + analyse (one command)
python -m policybench run --refresh  # re-check every URL; only new or changed files are processed
python -m policybench analyse      # re-run extraction, citation check, comparison, diff (no network)
python -m policybench status       # latest version, dates and plan type per source
python -m policybench evaluate     # score against the team's hand labels (tuning set)
python -m policybench evaluate --holdout   # held-out set, can be run once only
pytest                             # offline tests on clearly fake fixtures
```

Reference data is not committed. Put the CDC/NCHS ICD-10-CM file
`icd10cm-code-descriptions-2027.zip` in `data/refdata/icd10cm/fy2027/`
(see DATA_SOURCES.md). Without it, ICD-10 codes are checked by presence
in the source only.

## Architecture

```
config/sources.toml        10 topics x payers + Medicare baseline (URLs verified in Phase 1)
src/policybench/
  fetch.py         allow-listed hosts, robots.txt on every request, 4 s per host, cache, conditional refresh
  parse.py         PDF -> pages, HTML -> heading sections, NCD JSON -> fields (citation locations)
  meta.py          policy number; effective, last-review and next-review dates, kept separate
  plan_type.py     plan type from the document's own scope text, never from the URL
  ingest.py        SHA-256 versions: unchanged files are skipped, changed files become new versions
  refdata.py       ICD-10-CM list; CPT/HCPCS format checks and presence in the source
  extract_rules.py run A: rule-based extraction (no AI)
  llm.py           run B: swappable provider (cached | ollama); paid providers refused (budget 0)
  verify.py        citation checker + computed confidence + merging the two runs
  compare.py       normalisation, conflicts vs not-stated gaps, scoring with breakdown, audit checks
  diff.py          version diff (sentence level, page furniture ignored)
  mask.py          removes CPT descriptions from anything stored or shown
  evaluate.py      precision/recall per field and two-labeler agreement
  pipeline.py      runs it all and writes results/*.json
app/dashboard.py   Streamlit: ranked findings, side by side, source view, version diff, accuracy, review queue
validation/        labeling guide, policy sample, blank workbooks (the team fills them by hand)
```

How trust is enforced:
- **Citations.** Every "stated" value needs a quote. Plain code looks for
  the quote, after layout-only normalisation, in the cited page or section
  ("accepted"), then anywhere in the document ("corrected": the location is
  fixed), and otherwise rejects it. A rejected value is never compared and
  goes to the review queue. Codes are checked one by one: a code that is not
  in the source is removed.
- **Confidence.** Computed by code, never by the model:
  0.5 x quote check + 0.3 x agreement between the two runs + 0.2 x code checks.
- **Two runs.** If the two runs disagree, the field becomes "needs_review".
- **"Not stated" is not "no".** Silence is ranked as a gap, separately
  from true conflicts.
- **Populations.** Adult and adolescent decisions are never compared with
  each other. Asian-ancestry BMI thresholds are kept out of the general
  thresholds.

## Results (run of 2026-12-23, saved in results/)

- 42 documents processed: 10 topics, 3 payers plus Medicare NCDs, the
  previous official version of 5 NCDs (for the version diff) and the 2
  Medicare telehealth regulations (42 CFR 410.78, 414.65; hand-saved). The
  license-gated Medicare LCDs were skipped.
- Two extraction runs (rules + AI) on 22 documents covering 6 of the 10
  topics: bariatric surgery, hyperbaric oxygen, TAVR, cochlear implants,
  telehealth payment and rebundling payment. The other documents have the
  rules run only.
- Citation check: 395 quotes accepted, 1 corrected, 0 rejected. 22 values
  had no quote and are in the review queue: Medicare NCD numbers and plan
  types, which come from API metadata (current and previous versions), and
  the plan type of Aetna's multi-plan manual. 339 fields were "not stated".
- Two-run agreement: 143 of 157 shared fields agree. Of the other 14:
  - 7 are values one run missed:
    - the rules run misses modifier G0 in two telehealth policies;
    - the rules run misses the two Medicare CFR citation numbers and the
      Medicare audio-only modifiers;
    - the AI run missed Cigna's plan-type sentence in the HBOT and
      cochlear policies.
  - 7 are matching plan types that have no quote, because they come from
    API metadata or a multi-plan manual.
  All 14 are in the review queue.
- 86 findings: 27 conflicts, 57 not-stated gaps, 2 policies past their own
  next-review date.
- Top leads:
  - **Bariatric:**
    - SADI-S and endoscopic sleeve gastroplasty are covered at Cigna (SADI-S
      also at Aetna) but unproven at UnitedHealthcare.
    - Cigna's adult BMI thresholds are 5 points lower (35 alone, 30 with a
      comorbidity) than UnitedHealthcare's and Aetna's (40 / 35).
  - **Hyperbaric oxygen:**
    - All 3 commercial payers cover thermal burns, sudden sensorineural
      hearing loss, central retinal artery occlusion, intracranial abscess,
      avascular necrosis and severe blood-loss anemia. Medicare NCD 20.29
      does not.
    - Medicare covers actinomycosis; the commercial payers do not.
    - Cigna requires HBOT for sudden hearing loss to start within 4 weeks of
      onset; Aetna allows 3 months.
    - Aetna caps diabetic-wound HBOT at 60 sessions.
  - **TAVR:**
    - The commercial payers require symptoms; Medicare (NCD 20.32) also
      addresses asymptomatic severe aortic stenosis.
    - Aetna and Cigna state a minimum ejection fraction; Medicare requires an
      in-person evaluation by the operator; only Medicare and
      UnitedHealthcare state operator / hospital volume requirements.
    - Only Aetna addresses bicuspid stenosis and native aortic regurgitation.
  - **Cochlear implants:**
    - All 3 commercial payers cover single-sided / asymmetric hearing loss;
      Medicare NCD 50.3 does not.
    - The hearing-aid trial and minimum hearing-loss (dB) rules differ
      between Aetna and Cigna; UnitedHealthcare states a pediatric minimum
      age and defers part of its criteria to InterQual.
  - **Telehealth payment:**
    - UnitedHealthcare pays audio-only telehealth (modifier 93, POS 02/10);
      Aetna does not.
    - Aetna never pays the originating-site / transmission fee (Q3014,
      T1014); UnitedHealthcare pays it conditionally.
    - Aetna requires GT/95; UnitedHealthcare treats them as informational.
    - Medicare (42 CFR 410.78) is the baseline:
      - audio-only is paid only into the patient's home, with modifier 93 / FQ;
      - the home is an originating site only for listed purposes;
      - home mental-health telehealth needs an in-person visit within
        6 months, a rule neither commercial policy states;
      - asynchronous telehealth is paid only in Alaska/Hawaii demonstrations.
  - **Rebundling payment:**
    - UnitedHealthcare publishes its bundling-bypass modifier list, a
      modifier 25 rule and quarterly edit updates.
    - Aetna's public manual has none of these, but states a 24-month
      overpayment notice window.
- Version diffs: 6 pairs. 5 are real official before/after versions of
  Medicare NCDs:
  - cochlear implants 2005 -> 2022: hearing-test threshold 40% -> 60%;
  - vagus nerve stimulation for depression 2007 -> 2019: non-covered ->
    covered in CMS-approved studies;
  - hyperbaric oxygen 2006 -> 2017: topical oxygen moved to contractor
    discretion;
  - bariatric 2012 -> 2013: facility certification requirement dropped;
  - TAVR 2019 -> 2026: rewritten.
  The 6th pair is Cigna 0152 current vs. future copy (table of contents only).
- Extraction accuracy against hand labels (tune set V1, UHC bariatric, one
  labeler, results/validation.json): policy number, effective date and plan
  type matched; procedure codes precision 1.0 / recall 1.0 (30 of 30);
  prior authorization matched (both "not stated"); vendor deferral missed
  (labeler: InterQual, pipeline: none). 5 of 6 fields correct. The first
  scoring gave codes precision 0.433, because the label left out 17 codes.
  The labeler re-checked the page and corrected the label by hand; see
  validation/V1_DISAGREEMENTS.md. Indicative only: 1 policy.
- Holdout (V2, Aetna bariatric, scored once on 2026-12-24 with
  `evaluate --holdout`, one labeler; results/validation_holdout.json):
  policy number and effective date matched; procedure codes precision
  0.765 / recall 1.0 (52 matched, 16 extra); prior authorization matched
  (both "not stated"); plan type missed (labeler: Medicare Advantage,
  pipeline: not stated); vendor deferral missed (labeler: MCG, pipeline:
  not stated). 3 of 6 fields correct. Nothing was tuned after this run.

## Limitations

- www.cms.gov is blocked on our network: there are no NCCI PTP/MUE files
  and no official HCPCS list. HCPCS codes are checked by format and presence
  only. NCCI exists only on cms.gov, so rebundling is compared payer against
  payer. For telehealth, the Medicare rules (42 CFR 410.78 and 414.65) are
  the baseline. eCFR refuses automated clients, so a team member saved the
  two public pages by hand (data/manual/ecfr/, not committed). A fresh clone
  needs them saved again to re-ingest; the saved results already include them.
- Payment topics compare UnitedHealthcare with Aetna only. Cigna's payment
  policies are robots-disallowed, and Aetna's full set needs a portal login.
  Aetna's telemedicine policy dates from 2021 and is past its review date.
- The AI run (run B) covers 22 documents (6 of 10 topics). It was done
  in-session by Claude Opus 5.5, following the frozen prompt, and saved as
  cached responses, because the budget is $0 and no local model was running.
  The other 4 clinical topics have the rules run only (agreement scored
  0.5); their criteria and per-indication decisions are not extracted, so
  their findings are limited to code lists, vendor deferral and freshness.
- Medicare LCD details need the AMA/ADA/AHA license, which the owner
  accepts personally. They are skipped until then.
- Version diff: commercial payers publish only their current version
  (UnitedHealthcare keeps a change history inside each PDF, not old copies).
  The real version diffs therefore come from Medicare NCDs, whose earlier
  versions the CMS Coverage API serves. Every refresh stores changed payer
  files as new versions, so commercial diffs build up over time.
- The validation set is small: 4 policies sampled, 1 scored so far (V1, tune
  set, 6 fields, one labeler, so no two-person agreement). The brief asks
  for 10-15. See validation/README.md and results/validation.json.
- UnitedHealthcare breast reduction and parts of other topics defer to
  InterQual. Only that deferral is recorded.
- Not verified: a fresh `pip install` into a new environment and a
  networked ingest from a fresh clone. Verified: in a clean copy of the
  committable files, 36 of 36 tests pass and the dashboard renders from the
  saved results.

Findings are leads for review, not accusations or proven overpayments.
