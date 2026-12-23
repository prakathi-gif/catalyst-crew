# Phase 1: Source verification

Checked 2026-12-23 from the team's network with `tools/polite_fetch.py`
(robots.txt checked on every request, 4 s delay per host, cached) and
`tools/verify_sources.py` (machine-readable output: `docs/source_check.json`).
"UNCONFIRMED" marks anything not read in the document itself.

## Crawl permission by site

| Site | robots.txt result | Used for |
|---|---|---|
| www.uhcprovider.com | Allowed (`/restricted/` and referral directory disallowed) | UHC medical and reimbursement policies |
| www.aetna.com | CPB pages allowed; the CPB search-results page is disallowed | Aetna CPBs (URLs found by web search, then fetched directly) |
| static.cigna.com | `/assets/chcp/medical/`, `/dental/`, `/secure/` disallowed; `/assets/chcp/pdf/coveragePolicies/` allowed | Cigna medical coverage policies |
| api.coverage.cms.gov | No robots.txt; endpoints answer | Medicare NCDs (no license needed); LCD/article detail needs license |
| www.cms.gov, data.cms.gov | Access Denied (network block) | Not used |
| www.anthem.com | `/medicalpolicies` and all PDFs disallowed | Rejected |
| provider.humana.com, www.humana.com | Allowed | Humana (backup) |
| dctm.humana.com | `Disallow: /` | Not used |

Mirror hosts seen in search results and never used: `chk.static.cigna.com`,
`v.static.cigna.com`, `d.static.cigna.com`, `ams-prod.uhcprovider.com`,
`ams-gateway.uhcprovider.com`, `qawww.aetna.com`, `es.aetna.com`.

## Payer x topic table (clinical topics)

Plan type: UHC documents state in their own "Application" section that they
apply to UnitedHealthcare Commercial and Individual Exchange plans. Cigna
documents state they apply to "health benefit plans administered by Cigna
Companies". Aetna CPBs carry no Application section; the bariatric CPB notes
plan exclusions for "most Aetna HMO and QPOS plans". Aetna plan type is
recorded as **commercial, UNCONFIRMED by an explicit statement**.

Aetna "effective" is the CPB's original date; its version is the last-review
date. Vendor: "InterQual x1" in UHC files is the standard disclaimer, not a
deferral; deferrals are listed explicitly.

| Topic | Payer | Policy ID | Effective | Last review | Next review | Pages | Own criteria? |
|---|---|---|---|---|---|---|---|
| Bariatric surgery | UHC | 2026T0362SS | 12/01/2026 | n/a | n/a | 55 | Yes |
| | Aetna | CPB 0157 | 03/16/1997 | 07/21/2026 | 02/11/2027 | HTML | Yes |
| | Cigna | 0051 | 7/15/2026 | n/a | 7/15/2027 | 111 | Yes |
| Cochlear implants | UHC | 2026T0070II | 06/01/2026 | | | 3 | **Partly: main criteria refer to InterQual** |
| | Aetna | CPB 0013 | 08/02/1995 | 08/18/2026 | 01/14/2027 | HTML | Yes |
| | Cigna | 0190 | 11/15/2026 | | 11/15/2027 | 27 | Yes |
| Hyperbaric oxygen | UHC | 2026T0632J | 05/01/2026 | | | 25 | Yes |
| | Aetna | CPB 0172 | 08/27/1997 | 04/21/2026 | 02/11/2027 | HTML | Yes |
| | Cigna | 0053 | 5/15/2026 | | 5/15/2027 | 39 | Yes |
| Vagus nerve stimulation | UHC | 2026T0101NN | 01/01/2026 | | | 19 | Yes |
| | Aetna | CPB 0191 | 02/06/2004 | 03/31/2026 | 02/11/2027 | HTML | Yes |
| | Cigna | 0350 | 12/15/2026 | | 12/15/2027 | 25 | Yes |
| Transcatheter aortic valve | UHC | 2026T0557FF | 07/01/2026 | | | 40 | Yes |
| | Aetna | CPB 0826 | 01/13/2012 | 10/28/2026 | 09/23/2027 | HTML | Yes |
| | Cigna | 0501 | 12/15/2025 | | 11/15/2026 (passed: newer version may exist, UNCONFIRMED) | 63 | Yes |
| Breast reduction | UHC | MP.004.32 | 06/01/2026 | | | 3 | **No: refers to InterQual** |
| | Aetna | CPB 0017 | 10/06/1995 | 10/26/2026 | 01/14/2027 | HTML | Yes |
| | Cigna | 0152 (+ `mm_Future` copy, different file hash) | 11/15/2026 | | 8/15/2027 | 16 | Yes |
| Negative pressure wound therapy | UHC | 2026T0594O | 06/01/2026 | | | 18 | Yes |
| | Aetna | CPB 0334 | 08/16/1999 | 12/15/2026 | 03/25/2027 | HTML | Yes |
| | Cigna | 0064 | 5/15/2026 | | 5/15/2027 | 15 | Yes |
| Tumor sequencing | UHC | 2026T0588RR | 10/01/2026 | | | 105 | Yes |
| | Aetna | CPB 0352 (broad "Tumor Markers") | 09/13/1999 | 10/14/2026 | 04/08/2027 | HTML | Yes |
| | Cigna | 0520 | 10/1/2026 | | | 19 | Yes |
| CPAP / OSA treatment | UHC | 2026T0525WW | 11/01/2026 | | | 32 | Partly (oral appliances refer to InterQual) |
| | Aetna | CPB 0004 | 08/10/1995 | 10/06/2026 | 01/14/2027 | HTML | Yes |
| | Cigna | none own | | | | | **No:** 0158 covers surgical OSA only and points to separate "Sleep Disordered Breathing" guidelines (vendor, UNCONFIRMED) |
| Sleep studies | UHC | 2026T0334SS | 07/01/2026 | | | 18 | **Mostly no: main criteria refer to InterQual** |
| | Aetna | CPB 0004 | (same CPB) | | | | Yes |
| | Cigna | none own | | | | | No (as above) |
| Epidural steroid injections | UHC | 2026T0616O | 09/10/2026 | | | 14 | Yes |
| | Aetna | CPB 0016 + CPB 0722 | 07/31/1995 / 04/04/2006 | 10/06/2026 / 10/14/2026 | | HTML | Yes |
| | Cigna | eviCore co-branded MSK guideline | | | | 2 | **No: delegated to eviCore** |

## Medicare baseline

| Topic | Baseline | Effective | Needs license? |
|---|---|---|---|
| Bariatric surgery | NCD 100.1 v5 | 09/24/2013 | No |
| Cochlear implants | NCD 50.3 v3 | 09/26/2022 | No |
| Hyperbaric oxygen | NCD 20.29 v4 | 04/03/2017 | No |
| Vagus nerve stimulation | NCD 160.18 v3 | 02/15/2019 | No |
| Transcatheter aortic valve | NCD 20.32 v3 | 09/10/2026 | No |
| Tumor sequencing | NCD 90.2 v2 | 01/27/2020 | No |
| CPAP / OSA | NCD 240.4 v3 | 03/13/2008 | No |
| Sleep studies | NCD 240.4.1 v1 | 03/03/2009 | No |
| Breast reduction | LCD L35001 (Wellpoint Federal, Part A/B) | listed 07/14/2026 | **Yes** |
| NPWT | LCD L33821 (CGS + Noridian, DME MACs) | listed 12/07/2023 | **Yes** |
| Epidural steroid injections | 7 LCDs (Wellpoint Federal, Noridian, WPS, CGS, First Coast, Novitas, Palmetto) | various 2026 | **Yes** |

## Payment topics: the hard gap

| Payer | Public commercial payment policies? |
|---|---|
| UnitedHealthcare | **Yes**: e.g. Modifier Reference, Procedure to Modifier, Rebundling, Same Day/Same Service, Preventive Medicine (modifier 25 rules) under `/comm-reimbursement/` |
| Cigna | **No access**: all reimbursement policies are under `/assets/chcp/secure/` (robots-disallowed). Not fetched. |
| Aetna | **No access**: payment policies are on the Availity portal (login). Public provider manual and OfficeLink notices hold only fragments. |
| Anthem | **No access**: robots.txt disallows policies and PDFs. |
| Humana | **Partial**: index page is script-loaded; main document hosts disallowed (dctm) or unreachable (docushare). Some PDFs on assets.humana.com; the 2026 provider manual states some commercial payment rules (multiple-surgery reduction, assistant at surgery). |

**Humana rejected as a commercial backup.** Humana announced in February
2023 that it would exit employer group commercial medical products over
18-24 months (press release, news.humana.com). Its 2026 provider manual
contains no mention of "commercial" and states its multiple-surgery
reduction "for MA plans". Whether the exit is complete is UNCONFIRMED, but
no current Humana commercial policy was found.

**Decision (owner delegated to recommendation, 2026-12-23): option A.**
Payment topics compare UHC commercial reimbursement policies with Aetna's
public payment documents:

| Payment topic | UnitedHealthcare | Aetna | Medicare baseline |
|---|---|---|---|
| Rebundling (incidental, mutually exclusive, duplicate procedures) | Rebundling Policy 2026R0056A, Commercial and Individual Exchange, 6 pages | Provider manual (edition 6/26), section "Claims payment policy — rebundling", 89 pages | NCCI concepts; NCCI files unreachable (cms.gov blocked), so payer-vs-payer only |
| Telehealth payment and modifier rules (95, GT, 93, place of service) | Telehealth/Virtual Health Policy 2026R0046A, Commercial and Individual Exchange, 6 pages | Telemedicine and Direct Patient Contact Payment Policy, "Applies to: All medical products (including commercial and Medicare)", **last review June 2021, next review June 2022 (stale)**, 27 pages | CMS telehealth rules are on cms.gov (blocked), so payer-vs-payer only |

Aetna's telemedicine policy is past its own next-review date. It is still the
copy Aetna publishes openly; a newer one may exist on the Availity portal
(login, not used). This is recorded as a freshness finding, not as an error.

## Recommended topics

Clinical (8):
1. Bariatric surgery (3 payers + NCD), build first
2. Hyperbaric oxygen (3 + NCD)
3. Vagus nerve stimulation (3 + NCD)
4. Transcatheter aortic valve (3 + NCD)
5. Negative pressure wound therapy (3 + LCD)
6. Cochlear implants (Aetna + Cigna full, UHC partial + NCD)
7. Epidural steroid injections (UHC + Aetna; Cigna delegated + 7 LCDs)
8. Breast reduction (Aetna + Cigna; UHC defers to InterQual + LCD)

Alternates: tumor sequencing (3 payers + NCD, but very broad and hard to
align), CPAP (UHC partial + Aetna + NCD).
Rejected: sleep studies (only Aetna has full own criteria).

Payment (2):
9. Rebundling (UHC policy + Aetna manual section)
10. Telehealth payment and modifier rules (UHC policy + Aetna policy)

Final payer scope: UnitedHealthcare, Aetna, Cigna (3 payers). Anthem and
Humana rejected (see above).

Version-diff candidates: Cigna 0152 current vs `mm_Future` file (hashes
differ); UHC dated PDFs (to locate in Phase 2).

## Requirements map

| Requirement | Phase | File(s) |
|---|---|---|
| Source verification, crawl permission | 1 | `docs/SOURCE_VERIFICATION.md`, `docs/source_check.json`, `DATA_SOURCES.md` |
| 10 topics, >= 2 payment, 3-5 payers [C1, C2] | 1 (decision), 2 | this file, `config/topics.yaml` |
| Polite fetching (robots, rate limit, cache) | 1-2 | `tools/polite_fetch.py` -> `src/ingest/fetcher.py` |
| PDF/HTML ingestion, versions, effective vs last-review dates, incremental re-runs | 2 | `src/ingest/`, `src/db/schema.sql` |
| Plan type from Application text [C5] | 2 | `src/ingest/plan_type.py` + tests |
| Reference data, versioned [C3] (ICD-10-CM from CDC; HCPCS/NCCI fallbacks) | 2 | `src/refdata/`, `DATA_SOURCES.md` |
| Labeling template, guide, sampling, labelers, agreement [C4] | 3 | `validation/template.*`, `validation/GUIDE.md`, `validation/README.md` |
| Extraction schema, per-indication decisions, payment fields [C1] | 4 | `src/extract/schema.py` |
| Swappable free LLM, cached, $0 cap enforced | 4 | `src/llm/` |
| Citation checker with accepted/corrected/rejected counts | 4 | `src/verify/citations.py` |
| Computed confidence (no LLM self-confidence) | 4 | `src/verify/confidence.py` |
| Masking licensed text, short quotes, no CPT descriptions | 4 | `src/verify/redact.py` |
| Bariatric end to end + basic dashboard page | 4 | `src/compare/`, `app/` |
| All topics; tuning-set scores; frozen prompts | 5 | `prompts/`, `validation/results/tuning.*` |
| Precision/recall per field; two-person agreement | 5, 8 | `src/eval/` |
| Normalization (same service and population) | 6 | `src/normalize/` |
| Variation scoring, conflicts vs not-stated gaps, lead wording [C6] | 6 | `src/variation/` |
| Version diff (two real versions) | 6 | `src/diff/` |
| Dashboard: findings, side-by-side, source, diff, accuracy, review queue | 7 | `app/pages/` |
| Held-out test, run once | 8 | `validation/results/holdout.*` |
| README, AI_USAGE, DATA_SOURCES, .env.example, .gitignore, offline tests, offline demo | 2-8 | repo root, `tests/` |
| PPT_FACTS after every phase | all | `docs/PPT_FACTS.md` |
