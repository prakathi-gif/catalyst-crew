# V1 adjudication sheet (UHC bariatric surgery, tune set)

The pipeline was compared with labeler_1's answers on V1. The fields below
disagree. Each row gives where to look in the source PDF. **The labeler decides.
Claude did not change any label.** After re-checking, edit
`validation/labels/labeler_1_form.txt` by hand if needed, then run
`python -m policybench evaluate`.

| Field | Label | Pipeline | Evidence to check |
|---|---|---|---|
| procedure_codes | 13 codes | 30 codes | The page 5 code table also prints 43771, 43772, 43843, 43845-43848, 43860, 43865, 43881, 43886-43889, 64590 and 64595. These 17 are missing from the label. |
| prior_authorization | A (required) | not_stated | No "prior authorization", "precertification" or "pre-authorization" wording anywhere in the stored text. The label cites page 11, which is clinical-evidence text. Page 3 says "Medical records documentation may be required…", which is a records request, not prior authorization. Prior auth may be listed in UHC's separate prior-auth list, which counts as a different source. |
| vendor_deferral | E (other) | not_stated / none | The only vendor mention is the standard closing text on page 55 ("may also use tools developed by third parties, such as the InterQual® criteria…"). The policy's own criteria are written out in full. |

Also on V2 (holdout, unscored): policy number "2026T0362SS" is UHC's number,
not Aetna's (Aetna CPB 0157), and plan type "c. medicaid" looks like a slip.
Re-check both before the one-time `evaluate --holdout`.

Outcome (2026-12-24): the labeler re-checked the PDF and edited the form by
hand. Procedure codes: the 17 codes were added, so precision went from 0.433
to 1.0. Prior authorization: changed to C (not stated). Vendor deferral: the
labeler chose B (InterQual). That one is still a disagreement with the
pipeline, and it stays in the score as a miss.
