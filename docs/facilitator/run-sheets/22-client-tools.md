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

Run `python scripts/run_notebooks.py --match 22-client-tools --timeout 300` once. Every `messages.create` in the notebook turns thinking off with `thinking_off(model)` (`{"type": "disabled"}` on a Haiku 5.5 small role) and sizes its cap with `output_cap`: `max_tokens=500` per loop turn on Haiku 5.5, plus 512 thinking headroom on Sonnet 5.5 or 2048 on Opus 5.5. The loop guard checks the cap before each send. Tool search fails the bound check before it can use a request slot. Pass condition: the first cells print `repo root: ...`, `loaded N synthetic fraud alerts`, the first alert as JSON and `deployment: ...` (not `LIVE CALLS SKIPPED:`); the tool-definition cell prints `tools: get_alert, get_card_profile`; the loop prints one `--- assistant turn N | ... ms stop_reason=... ---` header per turn with `[i] text` or `[i] tool_use id=... name=... input=...` lines, a `tool_result {...}` line per executed tool, and ends on a turn whose `stop_reason` is not `tool_use`, then the `[nb22] ... request(s) | in ... out ... | ~$... of $0.08 ceiling` summary; the tool-search cell prints `NOT RUN: tool search has no enforceable sampling-pass limit`, explains that tool search remains untested and reports zero requests in its $0.03 guard.

Do not present `NOT RUN` as a tool-search compatibility result. The pinned SDK's regex and BM25 parameter types have no service-side sampling-pass limit. Both the cell and validation ledger decline the call before sending, independent of available dollars. Keep tool search incomplete in the validation record.

The client-side loop creates a fresh guard each time it runs, and `range(5)` stops after five turns before the turn or request ceiling can fire, so a `BudgetExceeded` here almost always comes from the cost ceiling: read the exception text: `cost ceiling reached: projected $... exceeds $0.08` is the usual cause (the projected spend for the next call would pass the cap). Show it as the spend control. A loop that simply ends after turn 5 with `stop_reason=tool_use` and no text answer hit its iteration limit: that is an incomplete triage, not a completed answer and not a guard exception.

## Talk track (under two minutes)

Say: "This is the raw tool protocol with nothing hidden. Claude returns `tool_use` blocks; our code runs the lookup and sends back `tool_result` blocks with matching ids; we stop when `stop_reason` is no longer `tool_use`. The tools run in our process, not inside the model, and a turn ceiling stops a loop that will not end. Thinking is turned off where the model allows it, so the output cap is spent on tool calls and the answer. Then tool search: definitions marked `defer_loading` are only loaded when Claude finds them."

Avoid saying: "Claude executes the tools" (the client does), "read-only tools need no limits" (the notebook caps turns, requests and spend), or "tool search is verified on Foundry" (the cell has not been run live; the compatibility row is documentation-derived).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario | `import json, os, sys` | Finds the repo root, puts `src/` on the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` so only Entra auth is possible | The key removal | No API keys in this workshop: Entra only | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.budget import BudgetGuard` | Loads `fraud_alerts` with `load_dataset` (`src/fsi_workshop/data.py`), prints the first alert, builds the Entra client for role `small` with `workshop_client`; a failure sets `LIVE = False` instead of raising | The synthetic alert fields | Synthetic data: no real cards or customers | `loaded N synthetic fraud alerts`, the first alert as indented JSON (truncated), `deployment: ...` | `LIVE CALLS SKIPPED: ...`: every later live cell prints a skip line; re-run preflight. Missing data: `python -m fsi_workshop.cli generate-data` |
| 2 | 1. Tool definitions | `TOOLS = [` | Declares two read-only tools (`get_alert`, `get_card_profile`) with JSON input schemas and a local `REGISTRY` that maps names to Python functions | `REGISTRY` | The schema is what Claude sees; the registry is what actually runs | `tools: get_alert, get_card_profile` | None needed: local only |
| 3 | 2. Execute the loop | `def dump_message(label, msg):` | Up to 5 turns under `BudgetGuard(max_usd=0.08, max_requests=5, max_turns=5)`; each turn calls `messages.count_tokens` with the tools, checks the guard against `MAX_OUT = output_cap(model, 500)` (500 on Haiku 5.5, 1012 on Sonnet 5.5, 2548 on Opus 5.5), then `messages.create` with `max_tokens=MAX_OUT`, `tools=TOOLS` (no `tool_choice`) and `**thinking_off(model)`, so no thinking block spends the answer's cap on Haiku 5.5; each `tool_use` is dispatched through `REGISTRY` and answered with a `tool_result` carrying the same `tool_use_id` | The `tool_use id=` and the matching `tool_use_id` in the `tool_result` line | The ids pair the request with our answer; the loop ends on the model's `stop_reason`, `range(5)` ends it after five turns if the model does not, leaving an incomplete answer | Per turn a `--- assistant turn N \| ... ms stop_reason=... ---` header and block lines; `tool_result {...}` lines; final turn with a text answer; the `[nb22]` guard summary | 429: wait and re-run once. `BudgetExceeded`: read the exception text: `cost ceiling reached: projected $... exceeds $0.08` is the usual cause (the projected spend for the next call would pass the cap); show it as the spend control. Five turns ending on `stop_reason=tool_use` means the loop ran out of iterations: the answer is incomplete. `KeyError` or `TypeError` on dispatch: the model asked for an unknown tool or argument; show the traceback as why dispatch needs error handling (notebook 25) |
| 4 | 3. Tool search | `if not LIVE:` | Builds the deferred definitions and checks `bounded_tool_passes`, the same function used by the validation ledger. No model request is sent. | The zero-request guard summary | The service can sample repeatedly. We have no enforceable upper bound for this request. | `NOT RUN: tool search has no enforceable sampling-pass limit` and an explicit untested result | Keep this limitation in the validation record. A larger allowance does not establish a bound. |

## Room risks and fallback ladder

- Each loop turn makes two calls (`count_tokens` and `create`), so a 3-turn triage is about six requests per learner with no tool-search send; run step 3 by table in a large room.
- Output tokens: each `messages.create` reserves its whole `max_tokens` against the deployment's OTPM (8000 per deployment in `config/models.yaml`). On Haiku 5.5 a 3-turn triage reserves 1500, so a room running step 2 together shares about sixteen loop turns per minute. If the small role is not Haiku 5.5, `output_cap` adds thinking headroom (512 on Sonnet 5.5, 2048 on Opus 5.5) and each call reserves more.
- Request ceilings: the loop guard allows 5 requests and $0.08 (only `create` calls are recorded; `count_tokens` is not), the tool-search guard 1 request and $0.03. Both guards are created fresh each time their cell runs.
- The tool-search section is untested because the pre-send bound is unavailable.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- Which of your bank's lookups would you expose as client tools first, and who owns the code that runs them?
- How many turns would you allow a fraud triage loop before a human takes over?
- At what catalogue size would tool search pay for itself in input tokens?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [tool use](../../07-tool-use.md). Tool search is declined before send and remains untested. The `tool-search` row in the [compatibility matrix](../../../config/compatibility.yaml) remains documentation-derived.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
