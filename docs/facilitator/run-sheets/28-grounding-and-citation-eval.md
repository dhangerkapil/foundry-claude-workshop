---
lab: 28
notebook: 07-safety-and-evaluation/28-grounding-and-citation-eval.ipynb
mode: live-all
duration_min: 30
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic complaints dataset]
capacity: {rpm_per_learner: 3, itpm_per_learner: 2700, cold_start: false}
tasks: [EVL-007]
zt: [AI_081, AI_082, AI_083]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 28: Grounding and citation evaluation for complaint answers

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 30 minutes. The last cell raises `AssertionError` on purpose if any answer is truncated, uncited or quotes text that is not in its source.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 28-grounding-and-citation-eval --timeout 300` once. Pass condition: the setup cell prints `naive quote in wrapped source: False` and `normalised quote in wrapped source: True` (the whitespace lesson) and `deployment: ...` (not `LIVE CALLS SKIPPED:`); the evaluation cell prints a JSON list of three objects with `id`, `stop_reason`, `citations`, `grounded` and `guardrail`, then the `[nb28] ... request(s) | in ... out ... | ~$... of $0.08 ceiling` summary; the summary cell prints `complete responses:`, `answer citation coverage:`, `citation integrity: x/y quotes found` and `lexical-overlap warnings:` lines, then `Interpretation: citation integrity passed; review overlap warnings separately.`

An `AssertionError` in the summary cell is the checker failing loud on a real defect in that run (truncation, a missing citation, or a quote not found): read which one, and decide whether to show it as the finding. Overlap warnings alone do not fail the cell.

## Talk track (under two minutes)

Say: "Citation-looking text is only useful if the quote exists. We ask Claude for a short answer with verbatim quotes, then check each quote against the complaint after normalising whitespace, because a checker that calls a line-wrapped quote fabricated is loud and wrong. We keep two signals apart: quote integrity, and a crude word-overlap warning on the prose."

Avoid saying: "this proves the answers are correct" (it checks quotes exist, not that the answer is right), "an overlap warning means fabrication" (the threshold is uncalibrated and warned on correct answers in earlier measurements), or "Foundry groundedness detection covers this" (it is not available for Claude deployments).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario | `import json, os, re, sys` | Finds the repo root, puts `src/` on the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` | The key removal | Entra only, no keys | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.budget import BudgetGuard` | Loads the first three complaints; wraps the first narrative at 70 characters and tests a 140-character quote with plain `in` and with `squash` (collapse whitespace); builds the Entra client for role `small` | The `False` then `True` pair | Normalise before you call a quote fabricated | `naive quote in wrapped source: ...`, `normalised quote in wrapped source: ...`, `deployment: ...` | Missing data: `python -m fsi_workshop.cli generate-data`; `LIVE CALLS SKIPPED: ...`: re-run preflight |
| 2 | Example scenario, third code cell | `SYSTEM = """\` | Three `messages.create` calls (`max_tokens=900`, `system=SYSTEM` asking for JSON with `answer` and verbatim `citations`) under `BudgetGuard(max_usd=0.08, max_requests=3, max_turns=3)`; `extract_json` parses fenced or bare JSON (a parse failure is recorded, not raised); `grounded` counts quotes found after `squash`; `guardrail` is `check_output` (`src/fsi_workshop/guardrails.py`) with its lexical-overlap check against the narrative | `citations` against `grounded` per row | A bracketed ID is worth nothing unless the quote is really there | The JSON list of three result objects, the `[nb28]` guard summary | 429: wait and re-run once. A row with `"citations": 0` and `"grounded": 0`: most likely the reply was not JSON (the printed rows never include `parse_error`; the parse error is kept only in a temporary variable), and the next cell will fail on coverage. To confirm for the last complaint, a scratch cell `print(parsed.get("parse_error")); print(text[:500])` shows its parse error and raw reply with no extra call; earlier rows' raw replies are not kept, so re-run the cell to inspect them |
| 3 | Read the two signals separately | `if LIVE:` | Local: totals the results and raises `AssertionError` if any `stop_reason` is `max_tokens`, any answer has no citation, or any quote is not found | `citation integrity` separately from `lexical-overlap warnings` | Quote integrity is a gate; overlap is a "look at this row" signal | Four summary lines, then the `Interpretation:` line, or an `AssertionError` naming the failed check | `AssertionError` is the designed behaviour on a real defect: show which check failed and why; do not edit the assertion to pass |

## Room risks and fallback ladder

- Three calls per learner with up to 900 output tokens each; output tokens draw on OTPM, so stagger tables in a large room.
- The model may wrap JSON in prose or fences; `extract_json` handles both, but a non-JSON reply fails the coverage assertion.
- Overlap warnings are expected on correct answers (uncalibrated threshold); say so before the room sees them.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (step 1 still runs offline).

## Questions for the room and evidence

- Which of your analyst notes cite sources today, and does anything check that the quotes exist?
- Would you block an answer with a missing quote, or send it to a reviewer?
- How would you calibrate an overlap threshold before using it as a gate?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [safety and evaluation](../../08-safety-and-evaluation.md). No open check for notebook 28 is listed in the plan's "Open checks for the live run". Known issues in [known issues](../../../config/known-issues.yaml): `groundedness-threshold-uncalibrated` (the overlap checker warned on every measured row, including correct cited answers) and `no-foundry-content-filter-for-claude`.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
