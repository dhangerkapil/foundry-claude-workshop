---
lab: 22
notebook: 06-tool-use/22-client-tools.ipynb
mode: demo-then-hands-on
duration_min: 25
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic fraud_alerts dataset]
capacity: {rpm_per_learner: 7, itpm_per_learner: 7000, cold_start: false}
tasks: [TLS-001, TLS-010]
zt: []
last_verified: 2026-12-17
by: claude
audience: facilitator
---

# Notebook 22: Client-side tools for card-fraud alert triage

**Accepted on 2026-12-17.** Objective 4 ran live. Regex search selected a deferred tool. The service did not report the pass count. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts). Allow 25 minutes for the client loop and one tool-search request.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 22-client-tools --timeout 300` once. On Haiku 5.5, `thinking_off(model)` disables thinking and `output_cap` allows 500 output tokens per loop turn and 400 for search. Check these results before presenting the demo.

1. Setup prints the repository root, the synthetic alert count, the first alert, the deployment and `tools: get_alert, get_card_profile`.
2. The loop prints each turn and its block types, pairs each `tool_use` with a `tool_result`, and ends with a text answer and the `[nb22]` summary under the $0.08 guard.
3. Search prints the stop reason, sampling passes when reported, and the block types. Look for `server_tool_use`, `tool_search_tool_result` and a client `tool_use` for `get_alert` or `get_card_profile`. A successful demo prints `PASS: deferred tool selected after search` and `[nb22-tool-search] 1 request(s)`. Record `CHECK` as inconclusive.

The $0.03 search guard and validation ledger assume **at most 10 sampling passes**. They reserve ten times the full input estimate plus one output cap. The SDK exposes no pass limit for regex or BM25. If the receipt shows more than 10 passes, stop and keep the recorded result. Validation retains the reservation with cost unknown. Never count this attempt as a pass or retry it to obtain one.

The client-side loop creates a fresh guard each time it runs, and `range(5)` stops after five turns before the turn or request ceiling can fire, so a `BudgetExceeded` here almost always comes from the cost ceiling: read the exception text: `cost ceiling reached: projected $... exceeds $0.08` is the usual cause (the projected spend for the next call would pass the cap). Show it as the spend control. A loop that simply ends after turn 5 with `stop_reason=tool_use` and no text answer hit its iteration limit: that is an incomplete triage, not a completed answer and not a guard exception.

## Talk track (under two minutes)

“Follow the ID from Claude’s `tool_use` to our client’s `tool_result`. The client runs the lookup. The loop stops when Claude finishes or after five turns. Now watch the search blocks. We marked ten definitions with `defer_loading`. The service searches the catalog and loads the matches. The final block tells us which lookup Claude wants the client to run. We stop at selection here. One request can bill the input several times, so we budget for ten passes. The service can go beyond ten. If it does, we record the overrun and stop.”

Keep claims specific to the observed run. The demo uses regex search. The compatibility entry for BM25 remains documentation-derived.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario | `import json, os, sys` | Finds the repo root, puts `src/` on the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` so only Entra auth is possible | The key removal | No API keys in this workshop: Entra only | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.budget import BudgetGuard` | Loads `fraud_alerts` with `load_dataset` (`src/fsi_workshop/data.py`), prints the first alert, builds the Entra client for role `small` with `workshop_client`; a failure sets `LIVE = False` instead of raising | The synthetic alert fields | Synthetic data: no real cards or customers | `loaded N synthetic fraud alerts`, the first alert as indented JSON (truncated), `deployment: ...` | `LIVE CALLS SKIPPED: ...`: every later live cell prints a skip line; re-run preflight. Missing data: `python -m fsi_workshop.cli generate-data` |
| 2 | 1. Tool definitions | `TOOLS = [` | Declares two read-only tools (`get_alert`, `get_card_profile`) with JSON input schemas and a local `REGISTRY` that maps names to Python functions | `REGISTRY` | The schema is what Claude sees; the registry is what actually runs | `tools: get_alert, get_card_profile` | None needed: local only |
| 3 | 2. Execute the loop | `def dump_message(label, msg):` | Up to 5 turns under `BudgetGuard(max_usd=0.08, max_requests=5, max_turns=5)`; each turn calls `messages.count_tokens` with the tools, checks the guard against `MAX_OUT = output_cap(model, 500)` (500 on Haiku 5.5, 1012 on Sonnet 5.5, 2548 on Opus 5.5), then `messages.create` with `max_tokens=MAX_OUT`, `tools=TOOLS` (no `tool_choice`) and `**thinking_off(model)`, so no thinking block spends the answer's cap on Haiku 5.5; each `tool_use` is dispatched through `REGISTRY` and answered with a `tool_result` carrying the same `tool_use_id` | The `tool_use id=` and the matching `tool_use_id` in the `tool_result` line | The ids pair the request with our answer; the loop ends on the model's `stop_reason`, `range(5)` ends it after five turns if the model does not, leaving an incomplete answer | Per turn a `--- assistant turn N \| ... ms stop_reason=... ---` header and block lines; `tool_result {...}` lines; final turn with a text answer; the `[nb22]` guard summary | 429: wait and re-run once. `BudgetExceeded`: read the exception text: `cost ceiling reached: projected $... exceeds $0.08` is the usual cause (the projected spend for the next call would pass the cap); show it as the spend control. Five turns ending on `stop_reason=tool_use` means the loop ran out of iterations: the answer is incomplete. `KeyError` or `TypeError` on dispatch: the model asked for an unknown tool or argument; show the traceback as why dispatch needs error handling (notebook 25) |
| 4 | 3. Tool search | `if not LIVE:` | Estimates the full request, checks the ten-pass projection and sends one regex search with retries off | Search result followed by the selected tool name | Count the sampling passes separately from the single request | Block types, `PASS` and a one-request summary | On `CHECK`, inspect the blocks. Record a rejection as `FAIL`. Above ten passes, keep the `STOP` result and end the attempt. |

## Room risks and fallback ladder

- Each loop turn makes two calls (`count_tokens` and `create`). A three-turn triage plus one search makes seven calls per learner. Stagger step 3 by table in a large room.
- Output tokens: each `messages.create` reserves its whole `max_tokens` against the deployment's OTPM (8000 per deployment in `config/models.yaml`). On Haiku 5.5 a 3-turn triage reserves 1500, so a room running step 2 together shares about sixteen loop turns per minute. If the small role is not Haiku 5.5, `output_cap` adds thinking headroom (512 on Sonnet 5.5, 2048 on Opus 5.5) and each call reserves more.
- Request ceilings: the loop guard allows 5 requests and $0.08 (only `create` calls are recorded; `count_tokens` is not), the tool-search guard 1 request and $0.03. Both guards are created fresh each time their cell runs.
- If the ten-pass projection exceeds $0.03, the guard stops the search before sending. Show the projected cost and keep the search result pending.

For a fallback, use recorded output from the facilitator’s T-15 run, switch to demo-only, or skip the live call and tell the room what was omitted.

## Questions for the room and evidence

- Which of your bank's lookups would you expose as client tools first, and who owns the code that runs them?
- How many turns would you allow a fraud triage loop before a human takes over?
- At what catalogue size would tool search pay for itself in input tokens?

The [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) records the 17 December search. See [tool use](../../07-tool-use.md) and the `tool-search` row in the [compatibility matrix](../../../config/compatibility.yaml).

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
