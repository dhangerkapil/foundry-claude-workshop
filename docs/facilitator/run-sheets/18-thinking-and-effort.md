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

Run `python scripts/run_notebooks.py --match 18-thinking-and-effort --timeout 300` once. Pass condition: setup prints `role 'small' resolves to deployment : ...`; the legacy cell prints `legacy thinking.type=enabled accepted: NO (HTTP 400)` and the error text (no `CHECK:` line); the off cell prints `thinking.type=disabled      accepted=YES stop_reason=...` and `thinking.type=between_tools accepted=NO  BadRequestError: ...` on a Haiku 5.5 small role; the effort cell prints one `effort=... accepted=YES stop_reason=... output_tokens=... latency_ms=... cost=$...` line (or `accepted=NO error=...`) for each of `low`, `medium`, `high`, `xhigh`, `max`, then the `[nb18-thinking] ...` guard summary; the last cell prints `measured rows`, one dict per effort and the "One run is not a benchmark" line.

If the small role is not Haiku 5.5, the two off lines swap (Sonnet 5.5) or both fail (Opus 5.5): check which model the role maps to before you explain them.

## Talk track (under two minutes)

Say: "On the Claude 5.5 models, thinking is adaptive and you steer it with `output_config.effort`, not a token budget. The old `thinking.type=enabled` with `budget_tokens` is rejected with a 400, and we send it on purpose. Turning thinking off is model-specific: Haiku accepts `disabled`, Sonnet needs `between_tools`, Opus has no off value. So the thinking setting belongs per role in configuration. Then we run one prompt at five effort levels and read output tokens, latency and estimated cost, once."

Avoid saying: "higher effort gives better answers" (quality is not evaluated) or "max costs N times more than low" (one run on one prompt is not a benchmark; read today's numbers and say if the differences were small).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Matrix check | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, creates `BudgetGuard(max_usd=0.08, max_requests=8, label="nb18-thinking")` (`src/fsi_workshop/budget.py`) and the synthetic fraud prompt | The guard ceilings | Every effort call is checked against a dollar and request ceiling before it is sent | `role 'small' resolves to deployment : ...` | Config or sign-in error: re-run preflight from 00-setup |
| 1 | 1. Matrix check, second code cell | `from anthropic import BadRequestError` | One call with `thinking={"type": "enabled", "budget_tokens": 1024}` and `max_tokens=1088` (a valid budget, so only the mode can be refused); outside the budget guard | The 400 message naming thinking | Designed to fail: legacy extended thinking is refused on the 5.5 models | `legacy thinking.type=enabled accepted: NO (HTTP 400)` and up to 700 characters of the error | `accepted: YES`: record the date and deployment, the matrix is out of date. A `CHECK:` line: the 400 is about something else; read it. 429 or auth errors are not caught: wait or re-run setup |
| 2 | Turning thinking off on the small role | `for off_value in ("disabled", "between_tools"):` | Two calls with `max_tokens=16`, `thinking={"type": "disabled"}` then `{"type": "between_tools"}`; outside the budget guard; any exception is caught and printed | Which off value the small role accepts | One of these is expected to fail; which one depends on the model | Two `thinking.type=... accepted=YES stop_reason=...` or `accepted=NO  <ErrorType>: ...` lines; on Haiku 5.5, `disabled` YES and `between_tools` NO | Both NO with a 429 or auth error type: not a thinking result; wait or re-run setup and run again |
| 3 | Turning thinking off on the small role, second code cell | `efforts = ["low", "medium", "high", "xhigh", "max"]` | Five calls, one per effort, each with `thinking={"type": "adaptive"}`, `output_config={"effort": ...}`, `max_tokens=4000`; `guard.check_before_request` before each, `guard.record` after; one retry on a 429 after the advertised wait (at most 65 s); `estimate_usd` from the configured prices; a `max_tokens` stop raises and stops the cell | `output_tokens` and `latency_ms` across the five lines | Read what this run shows; if the differences are small, say they are small | Five `effort=... accepted=YES stop_reason=... output_tokens=... latency_ms=... cost=$...` lines (or `accepted=NO error=...` for a refused level), then the guard summary line starting `[nb18-thinking]` with request count, tokens in and out, and `~$... of $0.08 ceiling` | `BudgetExceeded: ... request ceiling reached`: the cell was re-run without setup; re-run setup to reset the guard. `RuntimeError: effort=... truncated at max_tokens`: the comparison is invalid; do not present it. A second 429: wait a minute and re-run setup and this cell |
| 4 | Turning thinking off on the small role, third code cell | `print("measured rows")` | Prints the collected rows; no model call | The rows side by side | One run is not a benchmark | `measured rows`, one dict per effort, then the "One run is not a benchmark" line | None needed: local only |

## Room risks and fallback ladder

- Output-token pressure is the binding limit: the effort cell allows up to 4000 output tokens on each of five calls, and the small role in `config/models.yaml` has an OTPM of 8000 per deployment. A whole room running cell 3 together will hit 429s. Demo cell 3 on the facilitator's screen, then let learners run it staggered.
- The retry waits up to 65 seconds once; a second 429 fails that effort row rather than stopping the cell.
- Re-running cell 3 without re-running setup exhausts the 8-request guard and stops with `BudgetExceeded`.
- Learners whose small role maps to another model see different off results; that is the lesson, not a bug.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the per-effort measurements; the off matrix still stands on the 2026-12-15 probe).

## Questions for the room and evidence

- Where in your configuration would the per-role thinking setting live, and who reviews a change to it?
- Which of your workloads justify `high` or above, given the output-token ceiling you share?
- What would you need beyond one run to claim one effort level is cheaper for the same quality?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [model behaviour](../../06-model-behaviour.md). The off matrix is from [the 2026-12-15 thinking-modes probe](../../probes/2026-12-15-thinking-modes.md) (raw HTTPS on Hosted on Azure), not from this notebook. Open check for the live run: the two 16-token off calls on the small role are new and run outside the budget guard, like the legacy `enabled` cell. See the `adaptive-thinking`, `extended-thinking-legacy` and `effort` rows in [config/compatibility.yaml](../../../config/compatibility.yaml).

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
