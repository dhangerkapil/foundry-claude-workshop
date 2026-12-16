---
lab: 18
notebook: 05-model-behaviour/18-thinking-and-effort.ipynb
mode: demo-then-hands-on
duration_min: 35
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, configured model prices for the budget guard, docs/probes/2026-12-15-thinking-modes.md for the matrix]
capacity: {rpm_per_learner: 8, itpm_per_learner: 1024, cold_start: false}
tasks: [CLD-001, CLD-006, CLD-007]
zt: [AI_077, AI_107]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 18: Adaptive thinking and effort

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. The per-model "off" matrix in the notebook comes from the separate 2026-12-15 raw-HTTPS probe, not from a run of this notebook. Duration 35 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 18-thinking-and-effort --timeout 600` once (the effort cell paces itself to the 8,000 OTPM and can take about four minutes). Pass condition: setup prints `role 'small' resolves to deployment : ...`; the legacy cell prints `legacy thinking.type=enabled accepted: NO (HTTP 400)` and the error text (no `CHECK:` line); the off cell prints `thinking.type=disabled      accepted=YES stop_reason=...` and `thinking.type=between_tools accepted=NO  BadRequestError: ...` on a Haiku 5.5 small role; the effort cell prints one `<model> effort=... max_tokens=... complete thinking_blocks=... output_tokens=... latency_ms=... cost=$...` line for each of `low` (2000), `high` (8000) and `max` (8000, clamped to the OTPM), possibly preceded by `OTPM pacing: waited ...s ...` lines; a response that stopped at the cap shows `TRUNCATED (max_tokens): excluded from the comparison` instead of `complete`, and a refused request shows `accepted=NO <ErrorType>: ...`; then the `[nb18-thinking] ...` guard summary. The per-model cell prints one `effort=low max_tokens=1500` line each for the `sonnet` and `opus` roles (or `role ... is not configured` / `... skipped as a duplicate`) and the guard summary. The last cell prints `measured rows`, one dict per row, `compared: N complete responses; excluded (truncated or rejected): ...`, the `per model at effort=low:` lines and the "One run is not a benchmark" line.

If the small role is not Haiku 5.5, the two off lines swap (Sonnet 5.5) or both fail (Opus 5.5): check which model the role maps to before you explain them.

## Talk track (under two minutes)

Say: "On the Claude 5.5 models, thinking is adaptive and you steer it with `output_config.effort`, not a token budget. The old `thinking.type=enabled` with `budget_tokens` is rejected with a 400, and we send it on purpose. Turning thinking off is model-specific: Haiku accepts `disabled`, Sonnet needs `between_tools`, Opus has no off value. So the thinking setting belongs per role in configuration. Then we run one prompt at three effort levels, low, high and max, and once at low on Sonnet and Opus, and read output tokens, latency and estimated cost, once. A response that hits its cap is shown as truncated and left out of the comparison."

Avoid saying: "higher effort gives better answers" (quality is not evaluated) or "max costs N times more than low" (one run on one prompt is not a benchmark; read today's numbers and say if the differences were small).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Matrix check | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, disables SDK retries, creates `BudgetGuard(max_usd=0.08, max_requests=8, label="nb18-thinking")` and an `OtpmPacer`, defines `send_once` and the synthetic fraud prompt | The guard ceilings | Each probe and comparison is checked against a dollar and request ceiling before it is sent | `role 'small' resolves to deployment : ...` | Config or sign-in error: re-run preflight from 00-setup |
| 1 | 1. Matrix check, second code cell | `from anthropic import BadRequestError, RateLimitError` | One call with `thinking={"type": "enabled", "budget_tokens": 1024}` and `max_tokens=1088` (a valid budget, so only the mode can be refused). The guard counts the attempt before sending | The 400 message naming thinking | Designed to fail: legacy extended thinking is refused on the 5.5 models | `legacy thinking.type=enabled accepted: NO (HTTP 400)` and up to 700 characters of the error | `accepted: YES`: record the date and deployment, the matrix is out of date. A `CHECK:` line: the 400 is about something else; read it. A 429 makes the probe inconclusive. Authentication errors stop the run |
| 2 | Turning thinking off on the small role | `for off_value in ("disabled", "between_tools"):` | Two calls with `max_tokens=16`, `thinking={"type": "disabled"}` then `{"type": "between_tools"}`. The guard counts both attempts. HTTP 400 and 429 are printed | Which off value the small role accepts | One of these is expected to fail; which one depends on the model | Two `thinking.type=... accepted=YES stop_reason=...` or `accepted=NO  <ErrorType>: ...` lines; on Haiku 5.5, `disabled` YES and `between_tools` NO | A 429 gives no evidence about the mode. Continue to the ladder |
| 3 | Effort ladder on the small role | `EFFORT_CAPS = {effort: OtpmPacer.cap(model, wanted)` | Three calls (`low`, `high`, `max`) with `thinking={"type": "adaptive"}`, `output_config={"effort": ...}` and per-effort caps 2000/8000/8000 (`max` wants 16000 but is clamped to the deployment's 8000 OTPM by `OtpmPacer.cap`, `src/fsi_workshop/budget.py`); `guard.begin_request` then `OtpmPacer.wait_for` before each (sleeps until this kernel's reservations from the last minute leave room, about two minutes in total), `guard.record_usage` after; a 429 is recorded once and excluded. `estimate_usd` from the configured prices. A `max_tokens` stop is recorded as truncated, not raised | `max_tokens`, `thinking_blocks`, `output_tokens` and `latency_ms` across the three lines | Higher effort spends more of the cap on thinking; the cap is the OTPM, so `max` can still truncate. Read what this run shows; if the differences are small, say they are small | Up to two `OTPM pacing: waited ...s ...` lines; three `<model> effort=... max_tokens=... complete ...` lines (`TRUNCATED (max_tokens): excluded from the comparison` for a capped one, `accepted=NO <ErrorType>: ...` for a refused one), then the `[nb18-thinking]` guard summary with request count, tokens in and out, and `~$... of $0.08 ceiling` | `BudgetExceeded`: the cell was re-run without setup; re-run setup to reset the guard. `max` TRUNCATED: a real result at the OTPM cap; say so and compare only the complete rows. `accepted=NO RateLimitError`. Leave the rejected row in place and continue to the next model |
| 4 | Per-model comparison at one effort | `COMPARE_EFFORT, COMPARE_CAP = "low", 1500` | One `effort=low`, `max_tokens=1500` adaptive call each on the `sonnet` and `opus` roles (adaptive is the only mode all three models accept); roles not configured or resolving to the small-role deployment are skipped and say so | The Sonnet and Opus lines next to the small role's `low` line | Same prompt, same effort, three models, once; an observation, not a benchmark | Two `<model> effort=low max_tokens=1500 ...` lines (or skip lines), then the guard summary | `role ... is not configured`: the comparison shows only the configured roles; that is fine |
| 5 | Per-model comparison, second code cell | `print("measured rows")` | Prints the collected rows, the complete/excluded split and the per-model `low` rows; no model call | The `compared:` and `excluded` line | Truncated or refused rows are never compared as if they were complete | `measured rows`, one dict per row, `compared: N complete responses; excluded (truncated or rejected): ...`, `per model at effort=low:` lines, then the "One run is not a benchmark" line | None needed: local only |

## Room risks and fallback ladder

- Output-token pressure is the binding limit: the deployment reserves each call's whole `max_tokens` against its OTPM (8000 per deployment in `config/models.yaml`). The effort cell asks for 2000, 8000 and 8000 and paces itself so one kernel never exceeds the OTPM, but the pacer cannot see other learners: a room running cell 3 together will hit 429s. Demo cell 3 on the facilitator's screen, then let learners run it staggered (or let them run only the per-model cell).
- The three probes, three ladder rows and two model comparisons get one attempt each. Check for six attempts after the ladder and eight after the comparison when all three deployments are distinct. A 429 uses a slot, with no retry at either layer. The guard totals include only returned token usage.
- Re-running cells can exhaust the eight-request guard and stop the run with `BudgetExceeded`.
- Learners whose small role maps to another model see different off results; that is the lesson, not a bug.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the per-effort measurements; the off matrix still stands on the 2026-12-15 probe).

## Questions for the room and evidence

- Where in your configuration would the per-role thinking setting live, and who reviews a change to it?
- Which of your workloads justify `high` or above, given the output-token ceiling you share?
- What would you need beyond one run to claim one effort level is cheaper for the same quality?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [model behaviour](../../06-model-behaviour.md). The off matrix is from [the 2026-12-15 thinking-modes probe](../../probes/2026-12-15-thinking-modes.md) (raw HTTPS on Hosted on Azure), not from this notebook. Open check for the live run: the two 16-token off calls on the small role and the legacy probe share the eight-attempt guard. See the `adaptive-thinking`, `extended-thinking-legacy` and `effort` rows in [config/compatibility.yaml](../../../config/compatibility.yaml).

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
