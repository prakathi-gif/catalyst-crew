# Labeling guide

You are writing down, by hand, what each policy document actually says. Your
answers are the "answer key" we test the AI against. Please be exact.

## Rules

1. **Work alone.** Do not look at the other person's file until both are done.
2. **No AI.** Do not use ChatGPT, Claude, Copilot or any AI to read or answer.
3. **Use the local file** named on each sheet (row "local file"). That is the
   exact version the pipeline read. Page numbers come from that file.
4. **Only what the document says.** Do not use what you know or guess.
5. **"Not stated" is not "no".** If the document does not answer the
   question, choose STATUS = `not_stated` and leave ANSWER, QUOTE and
   LOCATION empty. Use ANSWER = `no` / `not_covered` / `not_required` only
   when the document clearly says so.

## The columns you fill (yellow)

| Column | What to write |
|---|---|
| ANSWER | The value. Use the drop-down when there is one. Dates as `YYYY-MM-DD` (e.g. `2026-12-01`). Numbers as plain numbers (`35`). Lists comma-separated. |
| STATUS | `stated` or `not_stated` |
| QUOTE | A short piece of text copied **exactly** from the document (copy-paste is best), up to about 25 words, that proves your answer. For code lists, write `code table`. |
| LOCATION | `page 3` for PDFs (the page number shown by your PDF viewer, starting at 1). For the Aetna web page, the heading the text is under, e.g. `Medical Necessity`. |
| notes | Anything unclear. Uncertain answers are fine; say why here. |

## Field by field

- **plan_type**: what the document's own scope text says ("This policy applies
  to ... Commercial benefit plans"). Do not decide from the web address.
  Aetna pages may have no scope sentence: then `not_stated`.
- **policy_number**: exactly as printed.
- **effective_date / last_review_date / next_review_date**: as printed on the
  first page or header. Only fill a date that is printed with that name.
- **vendor_deferral**: `InterQual`, `MCG` or `eviCore` only if the policy sends
  you to that tool for its main criteria ("refer to the InterQual criteria").
  A general disclaimer that mentions InterQual does not count: answer `none`.
- **prior_authorization**: only if THIS document says prior authorization /
  precertification is required. Otherwise `not_stated`.
- **procedure_codes**: every CPT/HCPCS code in the document's code tables
  (usually "Applicable Codes" or "Coding Information"), including codes listed
  as not covered. Codes only, **never the code descriptions**.
- **diagnosis_codes**: every ICD-10 code in the code tables, as printed. Keep
  ranges as printed (`Z68.35-Z68.45`).

Bariatric surgery (V1-V3):
- **adult_min_age**: the age at which adult criteria start, e.g. `18`.
- **adult_bmi_alone**: BMI that qualifies an adult with no other condition.
- **adult_bmi_with_comorbidity**: lower BMI that qualifies with a condition such as diabetes.
- **adolescent_coverage**: are there criteria under which adolescents are covered?
- **weight_loss_program_required**: does the policy require a prior
  supervised weight-loss / nutrition program?
- **covered_procedures / excluded_procedures**: in your own short words, e.g.
  "sleeve gastrectomy; gastric bypass". Not scored automatically.

Telehealth payment policy (V4):
- **telehealth_modifiers**: modifier codes the policy names, e.g. `95, GT, 93`.
- **place_of_service_codes**: e.g. `02, 10`.
- **audio_only_payable**: does the policy allow payment for any audio-only service?
- **payment_effect / documentation_required**: own words.

## Licensed text

Do not paste InterQual or MCG criteria, or CPT code descriptions, into the
sheet. Codes as numbers are fine.

## When both of you are done

Send both files back (they are in `validation/labels/`). We then compare
them, count where you agree, and the two of you settle each disagreement
together, writing the final answer and the reason. That is recorded in
`validation/README.md`.
