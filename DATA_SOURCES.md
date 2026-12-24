# Data sources

Draft started in Phase 1. Every entry below was checked on the date shown.
Payer and topic choices will be added once the payer x topic check is done.

## Access check (2026-12-23, from the team's network)

Our fetcher (`tools/polite_fetch.py`) reads each site's `robots.txt` before
every request, waits 4 seconds between requests to a site, and caches
responses in `.cache/` (never committed).

| Site | Purpose | robots.txt / access | Decision |
|---|---|---|---|
| www.uhcprovider.com | UnitedHealthcare policies | Allowed (only `/restricted/` and the referral directory are disallowed) | Use |
| www.aetna.com | Aetna Clinical Policy Bulletins | Allowed (search-results and some other paths disallowed) | Use |
| static.cigna.com | Cigna policies | Disallows `/assets/chcp/medical/`, `/assets/chcp/dental/`, `/assets/chcp/secure/` | Use only paths outside these; check each URL |
| www.anthem.com | Backup payer | Disallows `/medicalpolicies` and all `*.pdf` | **Rejected**: its policies may not be crawled |
| www.humana.com | Backup payer | Allowed for all crawlers except a few account paths | Use if a core payer has a gap |
| api.coverage.cms.gov | Medicare NCDs, LCDs, articles | No robots.txt (API returns 403 for that route); endpoints answer 200 | Use. LCD/article endpoints need the AMA/ADA/AHA license, which the owner accepts personally |
| www.cms.gov | NCCI PTP/MUE, ICD-10-CM, HCPCS files | **Access Denied**, also in the owner's browser | Not used. Not worked around (no VPN, no browser disguise) |
| data.cms.gov | CMS open data | **Access Denied** (same block) | Not used |
| ftp.cdc.gov | ICD-10-CM files (CDC/NCHS maintains ICD-10-CM) | `Disallow: /` | Script never downloads. The owner downloads the file by hand in a browser |
| clinicaltables.nlm.nih.gov | HCPCS lookup (NLM) | Address does not resolve on our network | Not used |

## Payers: chosen and rejected

| Payer | Decision | Reason |
|---|---|---|
| UnitedHealthcare | Chosen | Commercial medical and reimbursement policies are open; each states its plan scope in an "Application" section |
| Aetna | Chosen | Clinical Policy Bulletins open; payment policies mostly behind a login, but the public provider manual and telemedicine payment policy are open |
| Cigna | Chosen (clinical only) | Medical coverage policies open in an allowed folder; all reimbursement policies are in `/secure/` (robots-disallowed) |
| Anthem / Elevance | Rejected | robots.txt disallows medical policies and all PDFs |
| Humana | Rejected | Announced exit from employer commercial medical business (2023); 2026 provider manual has no commercial content; main document hosts disallowed or unreachable |

## Topics: chosen and rejected

Full evidence in `docs/SOURCE_VERIFICATION.md`.
- Chosen clinical: bariatric surgery, hyperbaric oxygen, vagus nerve
  stimulation, transcatheter aortic valve, negative pressure wound therapy,
  cochlear implants, epidural steroid injections, breast reduction.
- Chosen payment: rebundling; telehealth payment and modifier rules.
- Alternates: tumor sequencing (broad, hard to line up the same tests across
  payers), CPAP (Cigna has no own policy; UHC partly refers to InterQual).
- Rejected: sleep studies (UHC mostly refers to InterQual, Cigna has no own
  policy; only Aetna has full own criteria).

## Reference data plan (because www.cms.gov is blocked)

| Data | Source | How obtained | Fallback |
|---|---|---|---|
| ICD-10-CM FY2027 | CDC/NCHS `icd10cm-code-descriptions-2027.zip` | Downloaded by hand by the owner | Format check only |
| HCPCS Level II | none reachable | — | Format check plus presence in the source text (same rule as CPT) |
| NCCI PTP / MUE | none reachable | Optional: anyone who can open cms.gov may supply the files | Payment topics compare payers with each other and with CMS billing text in Coverage API articles |

### ICD-10-CM file received (2026-12-23)
- File: `icd10cm-code-descriptions-2027.zip`, from
  https://ftp.cdc.gov/pub/health_statistics/nchs/publications/ICD10CM/2027/
  (listing date 6/16/2026), downloaded by hand by the owner in a browser.
- Size 2,192,779 bytes, matching the listing. Zip integrity check passed.
- SHA-256 `93e3ad6004badf470c55bfe679b748ae88fd9b2b421851e409eec382c7713b9a`
- `icd10cm-codes-2027.txt` holds 74,879 billable codes (one per line).
- Only the code column is loaded; descriptions are not stored in results.

The loader is built so the missing files can be dropped into `data/refdata/`
later; their checks then switch on with no code change.

## Cleaning and processing steps (Phases 2-6)

1. Fetch only from allow-listed official hosts. robots.txt is checked on
   every request, at most one request per 4 s per host, with a local cache.
   Redirects that leave the allow-list are discarded.
2. Hash every file (SHA-256). Unchanged bytes are skipped; changed bytes
   become a new version, and older versions are kept.
3. Parse PDFs page by page, HTML by heading path, and NCD JSON by field.
   NCD text arrives HTML-escaped twice, so it is unescaped twice and the
   tags are removed.
4. For HTML list items with a nested list, keep the item's own lead-in
   sentence. Without this, the Aetna "BMI >= 35 with comorbidity" line was lost.
5. Read the header dates (effective, last review, next review) separately.
   Aetna dates come from the full page text. Plan type comes from the
   document's scope text, never the URL.
6. Normalise text for the citation check only: spacing, line breaks, dash
   and quote variants, dot leaders, (R)/TM signs and case. Words and
   numbers are never changed.
7. Take codes only from code-table sections. A code must appear in the
   source; ICD-10 codes are checked against the CDC FY2027 list.
8. Keep Asian-ancestry BMI thresholds (in parentheses in the UHC and Cigna
   policies) out of the general thresholds.
9. Mask CPT descriptions in everything written to results/ and shown in
   the dashboard. Only code numbers remain.
10. Version diff: remove page furniture (page numbers, running headers,
    table-of-contents leaders) and compare sentences.

## Alternatives used for blocked sources (2026-12-23, late evening)

- **Version diff.** The CMS Coverage API (allowed, no license needed for
  NCDs) serves earlier NCD versions. The previous version of each of the 5
  NCDs is configured with role "previous" and compared with the current one.
- **Medicare telehealth baseline.** The rules are federal regulations: 42 CFR
  410.78 (telehealth services) and 414.65 (payment and originating-site
  fee) on the official eCFR site. robots.txt allows the section pages, but
  eCFR redirects automated clients to unblock.federalregister.gov. We stopped
  there and did not work around it. Instead, a team member saves the two
  public pages in a browser. The pipeline reads them from data/manual/
  (git-ignored), accepts a file only if it contains its own official
  address, and fingerprints and versions it like a fetched file.
- **NCCI.** No alternative: it is published only on www.cms.gov, which is
  blocked on our network. Copies on other sites are not official and are
  not used.
- **Medicare LCDs.** These need the AMA/ADA/AHA license. Only the owner may
  read and accept it. We do not call the license endpoint ourselves. On
  2026-12-23 the owner tried to open the license page on the Medicare
  Coverage Database in a browser and got "access denied", so LCDs were not
  used. We did not try to get around the block. NCDs are the Medicare
  baseline for every clinical topic.
