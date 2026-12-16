---
lab: 24
notebook: 06-tool-use/24-approval-before-action.ipynb
mode: live-all
duration_min: 30
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic fraud_alerts dataset]
capacity: {rpm_per_learner: 5, itpm_per_learner: 4500, cold_start: false}
tasks: [TLS-002]
zt: [AI_184, AI_185]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 24: Approval before action for fraud tools

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 30 minutes. No card is ever blocked: the model can only request approval, and the execution demo runs on an in-memory ledger with a stub function.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 24-approval-before-action --timeout 300` once. Pass condition: the first cells print `repo root: ...` and `deployment: ...` (not `LIVE CALLS SKIPPED:`); the live loop prints `turn N stop_reason=...` per turn with text, `tool_use <name> {input}` lines and `tool_result {...}` lines, where any request tool returns `'status': 'APPROVAL_REQUIRED'` with a `request_id` and `idempotency_key`, then the `[nb24] ... request(s) | in ... out ... | ~$... of $0.08 ceiling` summary; the approval cell prints `PASS: self-approval rejected`, the `Maker-checker violation: 'claude' requested this action and cannot also approve it. ...` message, `first execution: {...'status': 'blocked'...}`, `retry execution with same idempotency key: ...`, `same result on retry: True` and an audit trail with `tool.request`, `tool.approved`, `tool.executed` and `tool.deduplicated` events.

Whether Claude calls `request_card_block`, `request_case` or neither in the live loop is the model's choice; any of these is a valid run. The approval cell is local and must pass every time.

## Talk track (under two minutes)

Say: "Reading an alert is free; blocking a customer's card is not. So the model never gets a `block_card` tool. It gets request tools that write to an approval ledger and return `APPROVAL_REQUIRED`. Then, outside the model, we show three controls: the requester cannot approve its own request, a second identity approves, and a retry with the same arguments returns the recorded result instead of acting twice."

Avoid saying: "the model decided to block the card" (it can only request), "this is production-ready approval" (the ledger is in memory, the analyst identity is a string), or "Claude enforces maker-checker" (the application does).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario | `import json, os, sys` | Finds the repo root, puts `src/` on the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` | The key removal | Entra only, no keys | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.approvals import ApprovalError, ApprovalLedger` | Loads `fraud_alerts`, creates an `ApprovalLedger` (`src/fsi_workshop/approvals.py`), declares `read_alert`, `request_card_block` and `request_case`; the request tools call `ledger.request(...)` and return `APPROVAL_REQUIRED`; builds the Entra client for role `small` | The tool descriptions: "Does not block it." | No tool in this list changes anything outside the ledger | `deployment: ...` | `LIVE CALLS SKIPPED: ...`: re-run preflight; missing data: `python -m fsi_workshop.cli generate-data` |
| 2 | Example scenario, third code cell | `if not LIVE:` | Up to 5 turns under `BudgetGuard(max_usd=0.08, max_requests=5, max_turns=5)`; each turn calls `messages.create` with `max_tokens=600` and `tools=TOOLS` (no `tool_choice`), dispatches each `tool_use` through `REGISTRY` and sends `tool_result` blocks back | Any `APPROVAL_REQUIRED` result and its `idempotency_key` | The model's strongest move is a request; a person decides | `turn N stop_reason=...` per turn, text, `tool_use` and `tool_result` lines, the `[nb24]` guard summary | 429: wait and re-run once. `BudgetExceeded`: the cell builds a fresh guard and `range(5)` stops before the turn or request ceiling can fire, so read the exception text: `cost ceiling reached: projected $... exceeds $0.08` is the usual cause (the projected spend for the next call would pass the cap); show it as the spend control. Five turns ending on `stop_reason=tool_use` means the loop ran out of iterations and the triage is incomplete. `TypeError` on dispatch: the model sent an unexpected argument; show it as why dispatch needs error handling (notebook 25) |
| 3 | Approval and execution are separate | `# This demonstration owns fresh local state so re-running the cell is safe.` | Local only: a fresh `ApprovalLedger`, a `block_card` request by `claude`, `approve` by `claude` raises `ApprovalError`, `approve` by `analyst-42`, `execute` with a stub `block_card`, then a second request with the same arguments (same SHA-256 idempotency key) approved and executed | `same result on retry: True` and `tool.deduplicated` in the audit trail | Maker-checker and idempotency live outside the model | `PASS: self-approval rejected`, the maker-checker message, `first execution: ...`, `retry execution with same idempotency key: ...`, `same result on retry: True`, one audit line per event | If `PASS` is missing or the retry is not deduplicated, stop: the helper is wrong, not the model |

## Room risks and fallback ladder

- Up to five calls per learner in the live loop; run step 2 by table in a large room.
- Learners may expect to see a card blocked by Claude; be clear that the only "blocked" status comes from the stub in step 3.
- The card id in a model-written `request_card_block` comes from the model; the ledger records it but does not verify it, so a human checker must.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (step 3 still runs offline).

## Questions for the room and evidence

- Which actions in your fraud platform would sit behind a request tool, and who is the checker?
- What should happen when a checker approves a request an hour after the alert was resolved?
- Where would you store the approval ledger so that it survives a restart and an audit?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [tool use](../../07-tool-use.md). No open check for notebook 24 is listed in the plan's "Open checks for the live run", and no entry in `config/known-issues.yaml` affects this lab. The memory tool note in the notebook is prose, not exercised here.

## Cleanup

No files or Azure resources are created; the ledgers are in memory and vanish with the kernel. The T-15 runner writes an executed copy under `.artifacts/executed/`.
