# Facts for the presentation

Only verified numbers, findings, decisions, failures and limitations.

## Phase 1: source verification (in progress)

Verified 2026-12-23:
- www.cms.gov and data.cms.gov return "Access Denied" on the team's network,
  for our script and for a normal browser. We did not work around it.
- The CMS Coverage API (api.coverage.cms.gov) is reachable and answered our
  test request.
- Cigna's robots.txt disallows `/assets/chcp/medical/`, `/dental/` and
  `/secure/` (our brief only knew about `/secure/`).
- Anthem's robots.txt disallows its medical policies and all PDFs, so Anthem
  was rejected as a backup payer.
- ftp.cdc.gov asks all crawlers not to download (`Disallow: /`). ICD-10-CM is
  downloaded by hand instead.
- Bug found and fixed: Python's robots.txt parser ignores rules written
  without a "User-agent" line, so our fetcher briefly allowed ftp.cdc.gov.
  One folder listing was requested before the fix; the cached copy was deleted.

Data reachable (verified 2026-12-23):
- CMS Coverage API: 345 NCDs listed; 8 match candidate topics (bariatric
  100.1, cochlear 50.3, HBOT 20.29, VNS 160.18, TAVR 20.32, NGS 90.2,
  CPAP 240.4, sleep testing 240.4.1). 936 final LCDs listed; LCDs exist for
  epidural steroid injections (7 contractors), reduction mammaplasty (L35001)
  and NPWT pumps (L33821, DME MACs). Full NCD text readable without a license.
- UnitedHealthcare commercial index: a commercial policy for all 11 candidate
  topics. Bariatric policy 2026T0362SS, effective 12/01/2026, 55 pages.
- Aetna CPB 0157 (obesity surgery): last review 07/21/2026, next review
  02/11/2027. The CPB list itself loads through a search page that robots.txt
  disallows, so CPB URLs are found by web search, then fetched directly.
- Cigna policy 0051 (bariatric): effective 7/15/2026, next review 7/15/2027,
  111 pages, under `/assets/chcp/pdf/coveragePolicies/` (allowed path).
  `chk.static.cigna.com` is a mirror copy and is not used.

Payer x topic check (verified 2026-12-23, details in docs/SOURCE_VERIFICATION.md):
- 34 payer documents fetched for 11 candidate topics; 8 NCDs read via API.
- Own criteria at all 3 core payers: bariatric, HBOT, VNS, TAVR, NPWT,
  tumor sequencing.
- UHC refers to InterQual for breast reduction, most of sleep studies, and
  parts of cochlear implants and OSA treatment.
- Cigna: epidural steroid injections go to an eviCore guideline; CPAP and
  sleep studies are not in a Cigna-authored policy (Cigna 0158 covers
  surgical OSA only).
- Sleep studies rejected (only Aetna has full own criteria).
- Payment policies: only UHC publishes commercial ones openly. Cigna's are
  robots-disallowed, Aetna's need a portal login, Anthem's are disallowed,
  Humana's are mostly unreachable. Open decision for the owner.
- Our brief said Cigna disallows only `/secure/`; it also disallows
  `/medical/` and `/dental/`. Policy PDFs live in an allowed folder.

Final scope (decided 2026-12-23):
- 3 payers: UnitedHealthcare, Aetna, Cigna. Anthem rejected (robots.txt),
  Humana rejected (no current commercial policies found; exit announced 2023).
- 10 topics: 8 clinical (bariatric, HBOT, VNS, TAVR, NPWT, cochlear, epidural
  steroid injections, breast reduction) + 2 payment (rebundling; telehealth
  payment and modifier rules).
- Payment topics are payer-vs-payer only: Medicare's NCCI and telehealth
  rules are on cms.gov, which is blocked on our network.
- Aetna's public telemedicine payment policy was last reviewed June 2021,
  past its own next-review date (June 2022).

Decisions:
- Budget is $0: free and local tools only.
- HCPCS codes are checked by format and presence in the source, not against a
  full list (no reachable official list).

Limitations so far:
- No NCCI PTP/MUE baseline unless someone who can reach cms.gov supplies it.

## Phases 4-7 (2026-12-23 evening) - verified from results/

Numbers (results/summary.json):
- 35 documents processed: 10 topics, UHC, Aetna and Cigna plus Medicare NCDs.
- Citation check: 224 accepted, 1 corrected, 0 rejected; 8 with no quote
  (Medicare metadata, sent to review); 190 not stated.
- Two-run agreement on the 4 bariatric documents: 39 of 40 shared fields.
- 42 findings: 9 conflicts, 31 not-stated gaps, 2 stale policies.
- 33 offline tests pass.

Top findings (leads for review):
- F001 SADI-S: covered at Aetna and Cigna, unproven at UHC. Score 81.2.
- F003 Endoscopic sleeve gastroplasty (code 43889): covered at Cigna,
  unproven at UHC. Score 81.2.
- F002 Vertical banded gastroplasty: covered at Aetna and Cigna, not
  covered by Medicare (NCD 100.1). Score 81.2.
- F004/F006 Adult BMI: Cigna 35 alone / 30 with comorbidity; UHC and Aetna
  40 / 35; Medicare covers only BMI >= 35 with a comorbidity. Scores 73.1
  and 41.7.
- F005 Telehealth modifiers: Aetna lists GT, 95, FR, FQ, 93, GQ; UHC lists
  95, GT, GQ, 93. Score 68.0.
- Stale: Aetna telemedicine policy past its June 2022 next-review date;
  Cigna TAVR past 2026-11-15.

Failures caught by our own checks (good story for "trust"):
- "TM" bug: Unicode normalisation turned the TM sign into the letters "TM",
  so true quotes were rejected. Found by the checker and fixed.
- Rules run read the Asian-ancestry BMI thresholds (37.5 and 27.5) as the
  general ones. The two-run disagreement flagged them; fixed.
- The version diff copied CPT descriptions; a masking step was added before
  anything is saved.

Limitations: see README "Limitations". Accuracy against hand labels: not
yet measured.

## Slide outline (for the team's deck)

1. Problem: payer policies differ and change, and are compared by hand. A
   gap can mean a missed overpayment rule.
2. What we built: public policies -> cited structured records -> ranked
   payment-integrity leads. Not a chatbot.
3. Scope: 3 payers (commercial only), 10 topics (8 clinical + 2 payment),
   Medicare NCD baseline, 35 documents. Why Anthem and Humana were rejected.
4. Pipeline diagram: fetch (robots.txt, rate limit) -> version (SHA-256) ->
   parse (page / section) -> two extraction runs -> citation checker ->
   compare -> dashboard.
5. Trust: every fact has a quote and a location; checked in plain code;
   computed confidence (0.5 quote + 0.3 agreement + 0.2 codes);
   "not stated" is not "no"; CPT descriptions masked.
6. Results in numbers: 224 / 1 / 0 citation check; 39 of 40 agreement;
   42 findings.
7. Top findings: F001, F003, F004 (side by side with quotes; dashboard
   screenshot).
8. Payment topics: telehealth modifiers; rebundling code lists; stale policy.
9. The checks caught our own mistakes (TM bug, Asian BMI thresholds, CPT masking).
10. Validation kit: 2 labelers, guide, tune/holdout split, set scoring;
    status of the scores.
11. Limitations and next steps: cms.gov blocked (no NCCI), AI run on 1
    topic only, LCD license, small validation set, version diff.
12. Demo: streamlit run app/dashboard.py (offline).

## Update 2026-12-23 late evening (limitations reduced) - verified from results/

- AI run B extended from 4 to 12 documents: + hyperbaric oxygen (4), telehealth
  payment (2), rebundling payment (2). Now 4 of 10 topics have both runs.
- Citation check: 308 accepted, 1 corrected, 0 rejected, 9 no quote, 236 not stated.
- Two-run agreement: 89 of 95 shared fields. Of the 6 differences: the rules
  run misses modifier G0 (twice); the AI run missed Cigna HBOT plan type;
  3 plan types have no quote.
- 63 findings: 21 conflicts, 40 gaps, 2 stale. 33 offline tests pass.
- New payment conflicts:
  - Audio-only telehealth: UHC pays (modifier 93, POS 02/10); Aetna does not.
    Score 81.2.
  - Originating-site / transmission fee (Q3014, T1014): UHC conditional,
    Aetna never. Score 73.1.
  - Telehealth modifier required: Aetna yes (GT/95); UHC no
    (informational). Score 65.0.
  - Bundling edit updates: UHC quarterly; Aetna as codes are published.
- New payment gaps: UHC publishes a bypass-modifier list and a modifier 25
  rule; Aetna's manual does not. Aetna states a 24-month overpayment notice
  window; UHC does not.
- Hyperbaric oxygen conflicts (each score 81.2):
  - Thermal burns, sudden hearing loss, retinal artery occlusion,
    intracranial abscess, avascular necrosis and severe blood-loss anemia
    are covered by all 3 commercial payers and not by Medicare NCD 20.29.
  - Actinomycosis is covered by Medicare only.
  - The sudden-hearing-loss start window differs: Cigna 4 weeks, Aetna
    3 months.
- Fresh-clone check: a clean copy of the committable files passes 33 of 33
  tests and the dashboard renders offline. Found and fixed there: `analyse`
  before `ingest` used to overwrite the demo results with empty ones; it
  now refuses.
- Still open: no NCCI (cms.gov blocked), 6 clinical topics rules-only, LCD
  license, thin version diff (payers publish only current versions),
  accuracy not yet measured.
- Slide 6 numbers now: 308 / 1 / 0 citation check; 89 of 95 agreement; 63 findings.
- Slide 8 (payment) now has 4 conflicts: audio-only, Q3014, modifier
  requirement, edit frequency.
- Add a slide: hyperbaric oxygen, where commercial payers cover 6
  conditions Medicare does not.

## Update: alternatives for blocked sources (verified)

- Version diff now uses real official versions: 5 Medicare NCD
  before/after pairs from the CMS Coverage API. Strongest examples:
  - cochlear implants (2005 -> 2022): test threshold 40% -> 60%;
  - VNS for depression (2007 -> 2019): non-covered -> covered under CED;
  - HBOT (2006 -> 2017): topical oxygen moved to contractor discretion;
  - bariatric (2012 -> 2013): facility certification dropped.
  Story: claims must be checked against the version in force on the date
  of service.
- eCFR (Medicare telehealth law) refuses automated clients. We stopped
  rather than work around it and added a hand-saved path (team saves the
  page; pipeline verifies it names its own address).
- NCCI still unavailable: published only on cms.gov, which is blocked.
- Numbers now: 40 documents; citation check 312 accepted, 1 corrected,
  0 rejected, 20 no quote (API metadata); 63 findings; 36 tests pass.

## Update: Medicare telehealth baseline added (verified)

- The team hand-saved 42 CFR 410.78 and 414.65 from eCFR. Both were
  accepted by the pipeline's check that each file names its own official
  address.
- Telehealth now compares UHC, Aetna and Medicare: 5 conflicts.
  - Audio-only: UHC yes, Aetna no, Medicare only into the home with
    modifier 93/FQ. Score 81.2.
  - Asynchronous: Aetna no; Medicare Alaska/Hawaii demonstrations only.
  - Originating-site fee: UHC and Medicare conditional (not for home);
    Aetna never.
  - Modifier: Aetna requires GT/95; UHC informational; Medicare only 93/FQ
    for audio-only.
  - Home as originating site: UHC yes; Medicare limited to listed purposes.
- Gap: Medicare requires an in-person visit within 6 months for home
  mental-health telehealth; neither commercial policy states it.
- Numbers now: 42 documents; citation check 327 accepted, 1 corrected,
  0 rejected, 22 no quote; 67 findings (23 conflicts, 42 gaps, 2 stale);
  36 tests pass.
- Two-run agreement now: 98 of 109 shared fields (6 real misses, 5 plan types without a quote).

## Update: TAVR and cochlear AI runs, label forms

- AI run now covers 22 documents, 6 of 10 topics (added TAVR, cochlear).
- Numbers now: 42 documents; citation check 395 accepted, 1 corrected,
  0 rejected, 22 no quote, 339 not stated; 86 findings (27 conflicts,
  57 gaps, 2 stale); 37 tests pass.
- Two-run agreement: 143 of 157 shared fields (7 real misses, 7 plan types
  without a quote). New AI miss: Cigna cochlear plan-type sentence (same
  pattern as the Cigna HBOT miss).
- TAVR leads: symptoms required commercially vs Medicare addressing
  asymptomatic stenosis; ejection-fraction floor at Aetna and Cigna;
  Medicare in-person operator evaluation; volume rules at Medicare and UHC.
- Cochlear leads: single-sided hearing loss covered by all 3 commercial
  payers, not by Medicare; Aetna vs Cigna differ on hearing-aid trial and
  dB floor; UHC defers part of its criteria to InterQual.
- Labeling: plain-text multiple-choice forms added because Excel was not
  usable. Accuracy numbers: still pending the team's labels.

## Final check 2026-12-24 (verified)

- 37 of 37 offline tests pass in a freshly created Python 3.14 environment
  (`pip install -e ".[dev]"`); the dashboard renders all 6 tabs from the
  saved results.
- Accuracy on the tune set (V1, UHC bariatric, 1 labeler; results/validation.json):
  - policy number, effective date, plan type: matched (3 of 3);
  - procedure codes: precision 0.433, recall 1.0 (13 labeled, 30 extracted:
    we read every code table, the labeler listed the main ones);
  - prior authorization and vendor deferral: missed (pipeline said "not
    stated", labeler found them). Honest failure to show.
- Re-scored 2026-12-24 10:48. The labeler re-checked V1 against the PDF and
  edited the form by hand (V1_DISAGREEMENTS.md):
  - policy number, effective date, plan type: matched (3 of 3);
  - procedure codes: precision 1.0, recall 1.0 (30 of 30);
  - prior authorization: matched (both "not stated");
  - vendor deferral: missed (labeler: InterQual; pipeline: none). Kept.
  - So 5 of 6 fields match.
- Holdout V2 (Aetna bariatric), scored once 2026-12-24 11:37
  (results/validation_holdout.json):
  - policy number and effective date matched;
  - prior authorization matched (both "not stated");
  - procedure codes precision 0.765, recall 1.0 (52 matched, 16 extra);
  - plan type missed (label: Medicare Advantage; pipeline: not stated);
  - vendor deferral missed (label: MCG; pipeline: not stated).
  - So 3 of 6 fields correct. Nothing was tuned after the run.
- No two-person agreement yet (single labeler).
- Slide 10 should show these numbers and say "1 policy, indicative only".
