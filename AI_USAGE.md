# AI usage

This file lists every AI tool and model used in the project, where it was
used, and how its output was checked.

| Tool / model | Where used | How checked |
|---|---|---|
| Claude Code (Anthropic, model Claude Opus 5.5) | Writing the pipeline code, tests and docs; planning | Offline tests (`pytest`, 36 tests); the team reviews code before each commit |
| Claude Code web search | Finding candidate policy URLs on payer domains (Phase 1); looking for an archived UHC policy version (none found) | Every URL was then fetched by our own fetcher, which obeys robots.txt. Header facts were read from the fetched document, not from search summaries |
| Claude Opus 5.5, in-session (extraction run B) | Structured extraction for 12 documents, using the frozen prompt `prompts/extract_v1.md`: bariatric surgery and hyperbaric oxygen (UHC, Aetna, Cigna, Medicare NCD), plus telehealth and rebundling payment (UHC, Aetna). Scripts: `tools/ai_run_*.py`. Saved as cached responses in `results/ai_runs/`, tied to each file's SHA-256 | Every quote went through the plain-code citation checker; codes went through the code checks; values were compared field by field with the rule-based run A. If the file changes, the cached answer is ignored |
| Ollama (free local model), optional | Same role as run B, via `LLM_PROVIDER=ollama` | Same checks. Not used for the saved results: the local server was not running |

Not used:
- No AI produced or filled in validation labels. The team labels by hand,
  without AI.
- The model's own confidence is never used. Confidence is computed from the
  quote check, the code checks and the agreement between the two runs.
- No paid API. The budget cap in `llm.py` is 0 paid calls, and paid
  providers are refused in code.

Errors the checks caught:
- The AI run missed Cigna's plan-type sentence in the hyperbaric oxygen policy. The two-run
  disagreement flagged it, and the field is in the review queue.
- A text-normalisation bug turned "™" into "TM", so quotes containing it
  were rejected. Fixed in `textnorm.py`; the checker then accepted them.
- The rule-based run read Asian-ancestry BMI thresholds (37.5 and 27.5) as
  the general thresholds. The two-run disagreement flagged it as
  needs_review. The rules were fixed, and both runs now agree.
