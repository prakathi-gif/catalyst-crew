# Validation set

## Sampling

The set was chosen before any extraction was run (`validation/policies.toml`):
- V1: UnitedHealthcare bariatric surgery, the build-first topic. Split: tune.
- V2: Aetna bariatric surgery. Split: holdout.
- V3: Cigna bariatric surgery. Split: holdout.
- V4: UnitedHealthcare telehealth payment policy, so that payment fields are
  scored. Split: holdout.

Because of the deadline (2026-12-24 09:00), the team labels **only V1 and
V4**, and only 6 fields: policy_number, effective_date, plan_type,
procedure_codes, prior_authorization, vendor_deferral. V2 and V3 are not
labeled. Note: Cigna text (V3) was read while the BMI rule was being fixed,
so V3 would no longer be a clean holdout if it were labeled later.

## Who labeled

Two team members (the project owner and a teammate). Each worked alone, by
hand, from the local copy of the document named on the sheet, without AI,
following `GUIDE.md`. Workbooks: `labels/labeler_1.xlsx` and
`labels/labeler_2.xlsx`.

Because Excel was not usable on the labelers' machine, the same questions are
also offered as plain-text forms (`labels/labeler_1_form.txt`,
`labels/labeler_2_form.txt`, built by `python -m policybench labelform`), with
multiple-choice letters for plan type, prior authorization and vendor
deferral. `evaluate` reads both formats; a form answer only fills a row the
same labeler left empty in the workbook. If a labeler sends answers in chat
instead, they are copied into that labeler's form word for word, with no
change, and that is noted under Status.

Holdout caveat: V2 (Aetna bariatric, HTML) is a holdout policy, but an Aetna
HTML parsing fix (lead-in text of a section) was made during the build before
the holdout was scored, so V2 is not a perfectly clean holdout. V3 and V4 are.

## Agreement and conflicts

`python -m policybench evaluate` reports, for rows labeled by both people,
the number of rows and the percentage on which they agree. Rows where they
disagree are settled by both labelers together in `labels/final.xlsx` (same
layout). Rows still unsettled are excluded from scoring and listed.

## Scoring

- Codes are scored as sets: precision and recall over individual codes.
- Fixed fields use exact match after light normalisation: case, ISO dates,
  and vendor "none" = not stated.
- If the label is "not stated" and we extracted a value, that is a false
  positive. If the label is stated and we missed it or got it wrong, that
  is a false negative.
- V1 (tune) may be scored many times. V4 (holdout) is scored once with
  `--holdout`; a marker file blocks a second run.

V4 note: the AI extraction of V4 was made after the prompt was frozen.
The prompt was not changed after V4 was read. One rules change was made
after V4's rules output was seen: repeated codes are now de-duplicated. It is
a general bug fix that changes no value, only removes repeats, but it is
disclosed here. The rules run's missed modifier G0 in V4 was left unfixed on
purpose.

## Status

- The second labeler was not available, so the forms were filled by one
  person (the project owner), by hand, without AI. **Agreement between two
  labelers was not measured.** Scores use `evaluate --single-labeler`, which
  writes this into the result file.
- Tune set V1 (UHC bariatric), scored 2026-12-23, 1 policy, 6 fields:
  policy number, effective date and plan type matched; procedure codes
  precision 0.433 / recall 1.0 (13 codes labeled, 30 extracted from the code
  tables); prior authorization and vendor deferral did not match (the
  pipeline said not stated). See `results/validation.json`.
- Error analysis of those V1 misses, with page evidence:
  [V1_DISAGREEMENTS.md](V1_DISAGREEMENTS.md). For all three, our reading of the
  source text supported the pipeline. Example: the 17 "extra" codes are printed in the
  page 5 code table. Claude changed no label.
- Re-scored 2026-12-24, after the labeler re-checked V1 against the PDF and
  edited the form by hand: 5 of 6 fields match. Procedure codes are now
  precision 1.0 / recall 1.0 (30 of 30), and prior authorization matches
  (both "not stated"). Vendor deferral is still a miss: the labeler says
  InterQual, the pipeline says none. It is kept as measured.
- Holdout V2 (Aetna bariatric) was scored once, on 2026-12-24, with
  `evaluate --holdout --single-labeler`:
  - policy number and effective date matched;
  - prior authorization matched (both "not stated");
  - codes precision 0.765 / recall 1.0;
  - plan type and vendor deferral missed (the pipeline said not stated; the
    labeler chose Medicare Advantage and MCG).
  - 3 of 6 fields correct. No changes were made after this run. One
    formatting fix was made before it: the labeler had typed the Q10 codes
    on the lines below "ANSWER:", and they were moved onto that line
    unchanged. V3 and V4 are unlabeled.
- Earlier note: Note: the label forms that were built list V1
  and V2 (not V4). labeler_1's form has answers for V2 as well; they have
  not been scored, and should be checked by the labeler before the one-time
  `--holdout` run.
- 4 policies, not the 10-15 the brief asks for. This is a deadline cut.
