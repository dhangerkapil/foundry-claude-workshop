---
lab: 23
notebook: 06-tool-use/23-parallel-and-tool-choice.ipynb
mode: live-all
duration_min: 25
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic fraud_alerts dataset]
capacity: {rpm_per_learner: 3, itpm_per_learner: 2400, cold_start: false}
tasks: [TLS-001]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 23: Parallel tool use and tool choice for fraud triage

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 25 minutes. The notebook observes what the endpoint returns for three `tool_choice` settings; it never executes the tools.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 23-parallel-and-tool-choice --timeout 300` once. Pass condition: the first cells print `repo root: ...` and `deployment: ...` (not `LIVE CALLS SKIPPED:`); the observation cell prints three blocks, `tool_choice auto: stop_reason=... tool_use_blocks=N`, `tool_choice any: ...` and `tool_choice specific get_alert: ...`, each followed by one indented `<tool name> {input}` line per tool call and an `OBSERVED: parallel tool calls returned` or `OBSERVED: no parallel tool calls in this run` line, then the `[nb23] ... request(s) | in ... out ... | ~$... of $0.08 ceiling` summary.

Note what your T-15 run returned for each setting, especially whether the specific `get_alert` choice returned extra tool calls: that is the observation the room discusses, and it can differ between runs.

## Talk track (under two minutes)

Say: "Three tools, three independent lookups, three settings. With `auto` Claude may or may not call tools; with `any` it must call at least one; with a named tool it must call that one. Whether the calls come back in parallel is something we measure on our endpoint, because a capacity plan needs observed behaviour, not an assumption."

Avoid saying: "Claude always calls tools in parallel", "a specific `tool_choice` guarantees only that tool is called" (the notebook says to measure it; an earlier reference run saw extra calls), or "the tools ran" (no `tool_result` is sent in this notebook).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario | `import json, os, sys` | Finds the repo root, puts `src/` on the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` | The key removal | Entra only, no keys | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.budget import BudgetGuard` | Loads `fraud_alerts`, picks the second alert, declares three read-only tool schemas (`get_alert`, `get_cardholder`, `get_transaction`) and builds the Entra client for role `small` with `workshop_client` | The three schemas: independent inputs, no dependency between them | Independent lookups are the case where parallel calls make sense | `deployment: ...` | `LIVE CALLS SKIPPED: ...`: re-run preflight; missing data: `python -m fsi_workshop.cli generate-data` |
| 2 | Example scenario, third code cell | `def observe(choice, label):` | Three `messages.create` calls with `max_tokens=500` and `tools=TOOLS`, under `BudgetGuard(max_usd=0.08, max_requests=3, max_turns=3)`: `tool_choice` `{"type":"auto"}`, `{"type":"any"}`, then `{"type":"tool","name":"get_alert"}`; counts the `tool_use` blocks in each reply | `tool_use_blocks=` for each setting, and the extra calls under the specific choice if any | Measure on your endpoint: the count is what you plan capacity on | Three `<label>: stop_reason=... tool_use_blocks=N` lines, tool lines under each, an `OBSERVED:` line each, the `[nb23]` guard summary | 429: wait and re-run once. `BudgetExceeded`: the cell builds a fresh three-request guard and makes exactly three calls, so the request ceiling does not fire on a normal run; read the exception text: `cost ceiling reached: projected $... exceeds $0.08` is the usual cause (the projected spend for the next call would pass the cap). Re-running the cell starts a fresh guard |

## Room risks and fallback ladder

- Three calls per learner in quick succession; the room firing step 2 together is the peak.
- Results vary run to run, so two learners can see different `OBSERVED:` lines; that is the point, not a fault.
- Because no tools run, the final answer is never produced; learners who want the full loop go back to notebook 22.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- If parallel calls do not come back, how much latency does your fraud triage add per alert?
- When would you force a specific tool, and what would you do if the reply contains other tool calls as well?
- Should web search ever be enabled for fraud triage at your bank?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [tool use](../../07-tool-use.md). No open check for notebook 23 is listed in the plan's "Open checks for the live run", and no entry in `config/known-issues.yaml` affects this lab. The web search note in the notebook (`web_search_20250305` only on Azure-hosted Claude) is prose from the [compatibility matrix](../../../config/compatibility.yaml), not exercised here.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
