---
lab: 22
notebook: 06-tool-use/22-client-tools.ipynb
mode: demo-then-hands-on
duration_min: 25
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic fraud_alerts dataset]
capacity: {rpm_per_learner: 7, itpm_per_learner: 7000, cold_start: false}
tasks: [TLS-001, TLS-010]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 22: Client-side tools for card-fraud alert triage

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 25 minutes. The tool-search cell's request shape has never been probed on this resource.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 22-client-tools --timeout 300` once. Pass condition: the first cells print `repo root: ...`, `loaded N synthetic fraud alerts`, the first alert as JSON and `deployment: ...` (not `LIVE CALLS SKIPPED:`); the tool-definition cell prints `tools: get_alert, get_card_profile`; the loop prints one `--- assistant turn N | ... ms stop_reason=... ---` header per turn with `[i] text` or `[i] tool_use id=... name=... input=...` lines, a `tool_result {...}` line per executed tool, and ends on a turn whose `stop_reason` is not `tool_use`, then the `[nb22] ... request(s) | in ... out ... | ~$... of $0.08 ceiling` summary; the tool-search cell prints `stop_reason: ... | input_tokens: ...`, one `[i] <type> <detail>` line per block and either `PASS: deferred tool selected after search` or `CHECK: no deferred fraud tool was called in this turn`, then the `[nb22-tool-search]` summary.

If the tool-search cell prints `FAIL: tool search rejected by this deployment: ...`, that is an open check for T24 (see Evidence): record it, and plan to show the tool-search section as demo-only. The cell creates a fresh guard each time it runs, and `range(5)` stops after five turns before the turn or request ceiling can fire, so a `BudgetExceeded` here almost always comes from the cost ceiling: read the exception text: `cost ceiling reached: projected $... exceeds $0.08` is the usual cause (the projected spend for the next call would pass the cap). Show it as the spend control. A loop that simply ends after turn 5 with `stop_reason=tool_use` and no text answer hit its iteration limit: that is an incomplete triage, not a completed answer and not a guard exception.

## Talk track (under two minutes)

Say: "This is the raw tool protocol with nothing hidden. Claude returns `tool_use` blocks; our code runs the lookup and sends back `tool_result` blocks with matching ids; we stop when `stop_reason` is no longer `tool_use`. The tools run in our process, not inside the model, and a turn ceiling stops a loop that will not end. Then tool search: definitions marked `defer_loading` are only loaded when Claude finds them."

Avoid saying: "Claude executes the tools" (the client does), "read-only tools need no limits" (the notebook caps turns, requests and spend), or "tool search is verified on Foundry" (the cell has not been run live; the compatibility row is documentation-derived).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario | `import json, os, sys` | Finds the repo root, puts `src/` on the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` so only Entra auth is possible | The key removal | No API keys in this workshop: Entra only | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.budget import BudgetGuard` | Loads `fraud_alerts` with `load_dataset` (`src/fsi_workshop/data.py`), prints the first alert, builds the Entra client for role `small` with `workshop_client`; a failure sets `LIVE = False` instead of raising | The synthetic alert fields | Synthetic data: no real cards or customers | `loaded N synthetic fraud alerts`, the first alert as indented JSON (truncated), `deployment: ...` | `LIVE CALLS SKIPPED: ...`: every later live cell prints a skip line; re-run preflight. Missing data: `python -m fsi_workshop.cli generate-data` |
| 2 | 1. Tool definitions | `TOOLS = [` | Declares two read-only tools (`get_alert`, `get_card_profile`) with JSON input schemas and a local `REGISTRY` that maps names to Python functions | `REGISTRY` | The schema is what Claude sees; the registry is what actually runs | `tools: get_alert, get_card_profile` | None needed: local only |
| 3 | 2. Execute the loop | `def dump_message(label, msg):` | Up to 5 turns under `BudgetGuard(max_usd=0.08, max_requests=5, max_turns=5)`; each turn calls `messages.count_tokens` with the tools, checks the guard, then `messages.create` with `max_tokens=500` and `tools=TOOLS` (no `tool_choice`); each `tool_use` is dispatched through `REGISTRY` and answered with a `tool_result` carrying the same `tool_use_id` | The `tool_use id=` and the matching `tool_use_id` in the `tool_result` line | The ids pair the request with our answer; the loop ends on the model's `stop_reason`, `range(5)` ends it after five turns if the model does not, leaving an incomplete answer | Per turn a `--- assistant turn N \| ... ms stop_reason=... ---` header and block lines; `tool_result {...}` lines; final turn with a text answer; the `[nb22]` guard summary | 429: wait and re-run once. `BudgetExceeded`: read the exception text: `cost ceiling reached: projected $... exceeds $0.08` is the usual cause (the projected spend for the next call would pass the cap); show it as the spend control. Five turns ending on `stop_reason=tool_use` means the loop ran out of iterations: the answer is incomplete. `KeyError` or `TypeError` on dispatch: the model asked for an unknown tool or argument; show the traceback as why dispatch needs error handling (notebook 25) |
| 4 | 3. Tool search: load tool definitions on demand | `if not LIVE:` | One `messages.create` (`max_tokens=400`) with `tool_search_tool_regex_20251119` plus ten tools all marked `defer_loading: true` (the two fraud tools and eight unrelated `legacy_report_NN` placeholders); the guard allows one request; a `BadRequestError` is caught and printed | The block types: `server_tool_use`, its result block, then a client `tool_use` | The search runs on the API side; the matched tool would still execute in our client | `stop_reason: ... \| input_tokens: ...`, `[i] <type> <detail>` per block, then `PASS: deferred tool selected after search` or `CHECK: no deferred fraud tool was called in this turn`, then the `[nb22-tool-search]` summary | `FAIL: tool search rejected by this deployment: ...` is a 400 caught by the cell: say so plainly, record it for T24, and do not retry with other version strings live |

## Room risks and fallback ladder

- Each loop turn makes two calls (`count_tokens` and `create`), so a 3-turn triage is about six requests per learner plus one for tool search; run step 3 by table in a large room.
- The tool-search request shape is unprobed on this resource; a 400 is a possible outcome, caught and printed as `FAIL:`.
- A `CHECK:` line is not a failure of the cell: the model may answer, or call a different tool, in that one turn.
- The dispatch has no error handling, so a malformed tool call stops the cell with a traceback.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- Which of your bank's lookups would you expose as client tools first, and who owns the code that runs them?
- How many turns would you allow a fraud triage loop before a human takes over?
- At what catalogue size would tool search pay for itself in input tokens?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [tool use](../../07-tool-use.md). Open check for the live run: the nb22 tool-search cell (`tool_search_tool_regex_20251119` with `defer_loading`) has not been probed; a 400 prints `FAIL:` and must be recorded in the plan, not hidden. The `tool-search` row in the [compatibility matrix](../../../config/compatibility.yaml) is the claim being tested.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
