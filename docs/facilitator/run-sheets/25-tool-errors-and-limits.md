---
lab: 25
notebook: 06-tool-use/25-tool-errors-and-limits.ipynb
mode: live-all
duration_min: 25
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC]
capacity: {rpm_per_learner: 4, itpm_per_learner: 3200, cold_start: false}
tasks: [TLS-002]
zt: [AI_184, AI_185]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 25: Tool errors and turn ceilings

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 25 minutes. The four diagnostic tools fail on purpose; the failures are the content.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 25-tool-errors-and-limits --timeout 300` once. Pass condition: the first cells print `repo root: ...` and `deployment: ...` (not `LIVE CALLS SKIPPED:`); the forcing cell prints four `--- forcing <tool> ---` blocks, each with `stop_reason: ...` and the dispatched `tool_result` dict: `raise_error` gives `'is_error': True` with `RuntimeError: fraud service timeout for ...`, `return_nothing` gives `NO_DATA: downstream returned no record.`, `return_malformed` gives the string `{not valid json` without `is_error`, and `legacy_card_system_lookup` gives `'is_error': True` with `Error: tool 'legacy_card_system_lookup' is declared but not implemented.`; then the `[nb25] ... request(s) | in ... out ... | ~$... of $0.08 ceiling` summary. The ceiling cell prints `turn 0 allowed`, `turn 1 allowed`, `turn 2 allowed`, `PASS: ceiling stopped the loop`, the `[nb25-ceiling] turn ceiling reached: 3 turns. ...` message and the `[nb25-ceiling] 0 request(s) ...` summary.

## Talk track (under two minutes)

Say: "Downstream systems fail. When they do, the failure becomes a `tool_result` the model can see, with `is_error` set, instead of a crash in our code. We force each failure mode once: an exception, no data, malformed data, and a tool we declared but never implemented. Then we show the turn ceiling that stops a loop which will not end."

Avoid saying: "Claude handled the error safely" (this notebook prints the `tool_result` blocks but does not send them back to the model, so no follow-up answer is shown), "malformed data is flagged" (it is passed through as content without `is_error`; ask the room whether it should be), or "async tools are covered" (their request shape was not probed).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario | `import json, os, sys` | Finds the repo root, puts `src/` on the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` | The key removal | Entra only, no keys | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.budget import BudgetExceeded, BudgetGuard` | Declares four tools, three implemented to fail and one (`legacy_card_system_lookup`) missing from `REGISTRY`; `dispatch` turns an unknown tool or an exception into `is_error: True`, `None` into `NO_DATA`, and passes strings through; builds the Entra client for role `small` | `dispatch`: every path returns a `tool_result`, none raises | The model sees the failure; the notebook keeps running | `deployment: ...` | `LIVE CALLS SKIPPED: ...`: re-run preflight |
| 2 | Example scenario, third code cell | `if not LIVE:` | Four `messages.create` calls with `max_tokens=300`, each with `tool_choice={"type":"tool","name":<tool>}` forcing one diagnostic tool, under `BudgetGuard(max_usd=0.08, max_requests=8, max_turns=8)`; each `tool_use` goes through `dispatch`; results are printed, not sent back | The four different `tool_result` shapes, and the missing `is_error` on the malformed case | Decide per failure what the model should be told; "no data" is not the same as "error" | Four `--- forcing <tool> ---` blocks with `stop_reason: ...` and one dict each, then the `[nb25]` guard summary | 429: wait and re-run once. No dict under a block: the forced call returned no `tool_use`; show it as a finding |
| 3 | Example scenario, fourth code cell | `ceiling = BudgetGuard(max_usd=0.08, max_requests=10, max_turns=3, label="nb25-ceiling")` | Local only: `check_turn` in `src/fsi_workshop/budget.py` raises `BudgetExceeded` once the turn index reaches `max_turns=3` | `PASS: ceiling stopped the loop` | A model can loop; the ceiling is in your code, not the model's | `turn 0 allowed` to `turn 2 allowed`, `PASS: ceiling stopped the loop`, the turn-ceiling message, a summary with 0 requests | If `PASS` does not print, stop: the guard is wrong |

## Room risks and fallback ladder

- Four quick calls per learner; the room firing step 2 together is the peak.
- Forced `tool_choice` should always produce a `tool_use` block; if one does not, the cell prints no dict for that tool rather than failing.
- Learners may read the printed `tool_result` blocks as the model's handling; say that the next turn is not run here.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (step 3 still runs offline).

## Questions for the room and evidence

- Should malformed downstream data reach the model as content, as an error, or not at all?
- What does your fraud platform tell the analyst when a lookup times out: nothing, a retry, or a flag on the case?
- What turn ceiling would you set for a triage loop, and who is alerted when it fires?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [tool use](../../07-tool-use.md). No open check for notebook 25 is listed in the plan's "Open checks for the live run", and no entry in `config/known-issues.yaml` affects this lab.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
