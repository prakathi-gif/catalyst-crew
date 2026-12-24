# PolicyBench: Policy Benchmarking Pipeline Across Top Payers

**Team name:** Catalyst Crew · **Team members:** Prakathi VM, Preethika SU

**EXL Payment Integrity Hackathon, Problem 1.** PolicyBench turns public payer
policies (UnitedHealthcare, Aetna and Cigna, commercial plans only) and the
Medicare NCD baseline into structured, cited records. It then compares them
and ranks the differences as **leads for payment-integrity review**. A lead
is not an accusation and not a proven overpayment.

> **Demo video** (2:22, captioned): [docs/PolicyBench_demo.mp4](docs/PolicyBench_demo.mp4) ·
> **Deck**: [docs/PolicyBench_deck.pptx](docs/PolicyBench_deck.pptx) ·
> runs offline from saved results, **no API key needed**

![Dashboard overview](docs/screenshots/overview.png)

## At a glance

| 42 | 10 | 86 | 27 | 395 / 0 | 143 / 157 |
|:-:|:-:|:-:|:-:|:-:|:-:|
| documents processed | topics (2 payment) | ranked leads | true conflicts | quotes accepted / rejected | fields where the two extraction runs agree |

Every finding links to the exact source text on each side. Confidence is
**computed by code**, never taken from the model.

---

## How it works

```mermaid
flowchart LR
    subgraph S["1 · Sources"]
        direction TB
        P1["UHC · Aetna · Cigna<br/>commercial policies"]
        P2["Medicare NCDs<br/>CMS Coverage API"]
        P3["42 CFR telehealth<br/>payment rules"]
    end
    subgraph I["2 · Ingest"]
        direction TB
        F["Fetcher<br/>allow-list · robots.txt<br/>4 s per host · cache"]
        V["Versioning<br/>SHA-256: skip unchanged,<br/>store changed"]
        PR["Parse<br/>PDF pages · HTML sections<br/>NCD fields"]
    end
    subgraph X["3 · Extract (two runs)"]
        direction TB
        A["Run A<br/>rules, no AI"]
        B["Run B<br/>AI, frozen prompt,<br/>cached responses"]
    end
    subgraph T["4 · Trust"]
        direction TB
        C["Citation checker<br/>plain code"]
        K["Computed confidence"]
        M["Mask licensed text"]
    end
    subgraph O["5 · Insight"]
        direction TB
        N["Normalize<br/>same service + population"]
        SC["Score and rank<br/>conflicts vs gaps"]
        D["Version diff"]
    end
    UI["Streamlit<br/>dashboard"]

    S --> F --> V --> PR
    PR --> A & B
    A & B --> C --> K --> M
    M --> N --> SC --> UI
    V --> D --> UI
```

One command runs everything: `python -m policybench run`. Re-runs only
process new or changed files.

### Citation checker: every "stated" fact must be in the source

```mermaid
flowchart TD
    E["Extracted field"] --> Q{"Status?"}
    Q -- "not_stated" --> NS["Null value, no quote needed<br/>ranked as a gap, never as 'no'"]
    Q -- "stated" --> H{"Quote found on the<br/>cited page / section?"}
    H -- yes --> ACC["✅ accepted"]
    H -- no --> AW{"Found elsewhere<br/>in the document?"}
    AW -- yes --> COR["🔧 corrected<br/>location fixed"]
    AW -- no --> REJ["❌ rejected<br/>never compared · review queue"]
    ACC & COR --> CC{"Codes check<br/>one by one"}
    CC --> KEEP["Code is in the source and valid<br/>(ICD-10-CM list · CPT/HCPCS format)"]
    CC --> DROP["Code not in source → removed"]
```

Result of the saved run: **395 accepted · 1 corrected · 0 rejected**. Another
22 values had no quote, so they went to the review queue, and 339 fields
were "not stated".

### Confidence is computed, never self-reported

```mermaid
flowchart LR
    QC["Quote check<br/>accepted / corrected / rejected"] -- "× 0.5" --> SUM(("confidence"))
    AG["Two-run agreement<br/>rules vs AI"] -- "× 0.3" --> SUM
    CD["Code checks<br/>ICD-10 list · CPT/HCPCS format · in source"] -- "× 0.2" --> SUM
    SUM --> R{"Runs disagree?"}
    R -- yes --> RQ["needs_review →<br/>review queue"]
    R -- no --> OK["used in comparison"]
```

### From two policies to a ranked lead

```mermaid
flowchart LR
    R1["Payer A record<br/>per indication"] --> NZ["Normalize<br/>same procedure ·<br/>same population<br/>(adult ≠ adolescent)"]
    R2["Payer B / Medicare<br/>record"] --> NZ
    NZ --> T{"Both sides<br/>state it?"}
    T -- "yes, and they differ" --> CF["Conflict"]
    T -- "one side silent" --> GP["Not-stated gap"]
    T -- "past own review date" --> ST["Stale policy"]
    CF & GP & ST --> SCR["Score = 100 × size ×<br/>payment relevance × confidence<br/>breakdown shown"]
    SCR --> L["Lead card:<br/>difference · why it matters for payment ·<br/>suggested audit check · source link per side"]
```

Conflicts and gaps are **ranked separately**, so a payer that says nothing is
never treated as a payer that says no.

### Refresh and versioning

```mermaid
sequenceDiagram
    participant R as policybench run --refresh
    participant F as Fetcher
    participant S as Payer site
    participant DB as SQLite versions
    R->>F: each configured URL
    F->>S: robots.txt check, then conditional GET (ETag)
    S-->>F: 304 Not Modified / new bytes
    F->>DB: SHA-256 of the content
    alt hash unchanged
        DB-->>R: skip (no re-extraction)
    else hash changed
        DB-->>R: new version (effective + last-review dates kept separate)
        R->>R: re-extract, re-check, re-compare, diff vs previous
    end
```

---

## Quick start

**Demo (no network, no API key):**

```
python -m venv .venv
.venv\Scripts\activate                 # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m streamlit run app/dashboard.py
```

The dashboard reads the saved results in `results/*.json`. Those files hold
our structured fields, short masked quotes, page or section locations, and
links to the official documents. They hold no full policy text.

**Full pipeline:**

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

## Dashboard

| Tab | What it shows |
|---|---|
| **Overview** | KPI cards, top leads, findings by topic, topic × payer heatmap |
| **Ranked findings** | Lead cards with score breakdown, quotes from each side, audit check, source links |
| **Side by side** | One topic across payers and Medicare, per field and indication |
| **Source view** | Every extracted value with its quote, location and citation status |
| **Version diff** | Sentence-level changes between real policy versions |
| **Accuracy** | Citation-checker counts, two-run agreement, tune and holdout scores |
| **Review queue** | Every `needs_review` item with computed confidence |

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
app/dashboard.py   Streamlit: overview + the 6 required views (7 tabs)
validation/        labeling guide, policy sample, forms (the team fills them by hand)
tools/             deck generator and demo-video recorder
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
- **Licensed text.** CPT descriptions and InterQual/MCG criteria are never
  stored or shown. If a policy defers to a vendor, only that fact is recorded.

## Validation

```mermaid
flowchart LR
    SM["Sample fixed<br/>before extraction"] --> SP{"Split"}
    SP --> TU["Tune set: V1<br/>UHC bariatric"]
    SP --> HO["Holdout: V2–V4<br/>never tuned on"]
    TU --> LB["Hand labels<br/>plain-text forms, no AI"]
    HO --> LB
    LB --> EV["evaluate<br/>codes as sets · fixed fields exact"]
    EV --> EA["Error analysis<br/>V1_DISAGREEMENTS.md"]
    EA -- "labeler re-checks the PDF" --> LB
    EV --> ONCE["evaluate --holdout<br/>run once, marker file blocks reruns"]
```

| Field | Tune V1 (UHC) | Holdout V2 (Aetna, scored once) |
|---|:-:|:-:|
| Policy number | ✅ | ✅ |
| Effective date | ✅ | ✅ |
| Plan type | ✅ | ❌ labeler: Medicare Advantage · pipeline: not stated |
| Procedure codes (precision / recall) | 1.0 / 1.0 (30 of 30) | 0.765 / 1.0 (52 matched, 16 extra) |
| Prior authorization | ✅ both "not stated" | ✅ both "not stated" |
| Vendor deferral | ❌ labeler: InterQual · pipeline: none | ❌ labeler: MCG · pipeline: not stated |
| **Fields correct** | **5 of 6** | **3 of 6** |

- Recall on codes is 1.0 on both policies: no labeled code was missed. Every
  miss is the pipeline saying "not stated"; none is a wrong value.
- The first V1 scoring gave codes precision 0.433, because the label left out
  17 codes that are printed in the page 5 code table. The labeler re-checked
  the page and corrected the label by hand (see validation/V1_DISAGREEMENTS.md).
- Nothing was tuned after the holdout run. One labeler only, so agreement
  between two labelers was not measured. Indicative only: 2 policies.
  See validation/README.md, results/validation.json and
  results/validation_holdout.json.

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

### Top leads

<details open>
<summary><b>Bariatric surgery</b></summary>

- SADI-S and endoscopic sleeve gastroplasty are covered at Cigna (SADI-S
  also at Aetna) but unproven at UnitedHealthcare.
- Cigna's adult BMI thresholds are 5 points lower (35 alone, 30 with a
  comorbidity) than UnitedHealthcare's and Aetna's (40 / 35).
</details>

<details>
<summary><b>Hyperbaric oxygen</b></summary>

- All 3 commercial payers cover thermal burns, sudden sensorineural
  hearing loss, central retinal artery occlusion, intracranial abscess,
  avascular necrosis and severe blood-loss anemia. Medicare NCD 20.29
  does not.
- Medicare covers actinomycosis; the commercial payers do not.
- Cigna requires HBOT for sudden hearing loss to start within 4 weeks of
  onset; Aetna allows 3 months.
- Aetna caps diabetic-wound HBOT at 60 sessions.
</details>

<details>
<summary><b>TAVR</b></summary>

- The commercial payers require symptoms; Medicare (NCD 20.32) also
  addresses asymptomatic severe aortic stenosis.
- Aetna and Cigna state a minimum ejection fraction; Medicare requires an
  in-person evaluation by the operator; only Medicare and
  UnitedHealthcare state operator / hospital volume requirements.
- Only Aetna addresses bicuspid stenosis and native aortic regurgitation.
</details>

<details>
<summary><b>Cochlear implants</b></summary>

- All 3 commercial payers cover single-sided / asymmetric hearing loss;
  Medicare NCD 50.3 does not.
- The hearing-aid trial and minimum hearing-loss (dB) rules differ
  between Aetna and Cigna; UnitedHealthcare states a pediatric minimum
  age and defers part of its criteria to InterQual.
</details>

<details>
<summary><b>Telehealth payment</b></summary>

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
</details>

<details>
<summary><b>Rebundling payment</b></summary>

- UnitedHealthcare publishes its bundling-bypass modifier list, a
  modifier 25 rule and quarterly edit updates.
- Aetna's public manual has none of these, but states a 24-month
  overpayment notice window.
</details>

### Version diffs

6 pairs. 5 are real official before/after versions of Medicare NCDs:

```mermaid
timeline
    title Real Medicare NCD changes found by the version diff
    2005 → 2022 : Cochlear implants : hearing-test threshold 40% → 60%
    2006 → 2017 : Hyperbaric oxygen : topical oxygen moved to contractor discretion
    2007 → 2019 : Vagus nerve stimulation (depression) : non-covered → covered in CMS-approved studies
    2012 → 2013 : Bariatric surgery : facility certification requirement dropped
    2019 → 2026 : TAVR : rewritten
```

The 6th pair is Cigna 0152 current vs. future copy (table of contents only).

## Requirements → where they are met

| Requirement | Where |
|---|---|
| PDF + HTML ingestion, versions, separate effective / last-review dates, incremental re-runs | `fetch.py`, `parse.py`, `meta.py`, `ingest.py` |
| Validated JSON per indication, with value · status · quote · location · confidence | `extract_rules.py`, `llm.py`, `prompts/extract_v1.md`, `results/records.json` |
| Payment fields (modifier, bundling, units, documentation, payment effect) | `pay_telehealth`, `pay_rebundling` topics |
| Citation checker in plain code with accepted / corrected / rejected counts | `verify.py`, `results/summary.json` |
| Normalization across payers and Medicare (same service and population) | `compare.py` |
| Validation kit: guide, forms, scorer, tune / holdout | `validation/`, `evaluate.py`, `labelform.py` |
| Variation engine with visible score breakdown; conflicts ranked apart from gaps | `compare.py`, `results/findings.json` |
| Version diff between real versions | `diff.py`, `results/diffs.json` |
| Dashboard: findings, side by side, source, diff, accuracy, review queue | `app/dashboard.py` |
| $0 budget enforced in code | `llm.py` (paid providers refused) |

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
- The validation set is small: 4 policies sampled, 2 scored (V1 tune, V2
  holdout), 6 fields each, one labeler, so no two-person agreement. The
  brief asks for 10-15. See validation/README.md.
- UnitedHealthcare breast reduction and parts of other topics defer to
  InterQual. Only that deferral is recorded.
- Verified: 37 of 37 tests pass in a freshly created environment
  (`pip install -e ".[dev]"`), and the dashboard renders from the saved
  results. Not verified: a networked ingest from a fresh clone.

## Next steps

1. Load NCCI PTP / MUE from a network that can reach cms.gov.
2. Label 10–15 policies with two labelers and measure agreement.
3. Extend the AI run to all topics with a free local model (Ollama).

---

*Findings are leads for review, not accusations or proven overpayments.*
See also: [DATA_SOURCES.md](DATA_SOURCES.md) · [AI_USAGE.md](AI_USAGE.md) ·
[validation/README.md](validation/README.md) · [docs/PPT_FACTS.md](docs/PPT_FACTS.md)
