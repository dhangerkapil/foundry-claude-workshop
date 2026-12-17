---
lab: 45
notebook: 13-agent-framework-and-workflows/45-agent-framework-claude.ipynb
mode: demo-then-hands-on
needs: [Claude small role, Entra ID inference access, agent-framework extra, D04 credit policy]
capacity: {requests_per_learner: 5, max_output_tokens: 600, cold_start: false}
tasks: []
zt: []
last_verified: 2026-12-17
by: claude
---

# 45 - Microsoft Agent Framework with Claude on Foundry

## Before (T-1)

From the repository root run `python scripts/run_notebooks.py --match 45-agent-framework-claude --timeout 600`.
Pass condition: the tool turn cites `[CP-2]` with audit rows for `lookup_policy_section`
and `compute_dscr`; the follow-up applies `[CP-1]`; the approval request prints the fixed
refusal with `model calls: unchanged`; the tight ceiling raises `MiddlewareFailure` with
`requests sent: 0`; the temperature probe prints `status 400` (the parameter is sent through
`client.anthropic_client` with `extra_body`, because the framework drops it from `agent.run` options).

Use the workshop `.venv` kernel with the `agent-framework` extra (exact pins:
`agent-framework-core` 1.27.0, `agent-framework-anthropic` 1.0.0b261112). Never install
the `agent-framework` meta-package.

## Talk track (under two minutes)

"The client knows Foundry and Entra ID; the agent owns instructions, tools and the
session; middleware wraps each layer. The cost ceiling sits on every model call, the
audit sits on every tool call, and the credit decision never reaches the model."

Avoid saying the refusal guard makes the assistant safe on its own: it is a pattern
match and a backstop for the instruction.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook, select workshop kernel | First code cell | Removes key variables; prints pins | Three package versions | No API key anywhere. | Pinned versions | Install the extra; never the meta-package. |
| 2 | Next code cell | Code under `Step 1` | Local functions only | DSCR 1.21x below 1.25x | Tools are plain Python. | Ten section titles, DSCR line | Regenerate synthetic data with setup. |
| 3 | Next code cell | Code under `Step 2` | Builds `AnthropicFoundryClient` with a token provider | Three middleware layers | One client, one agent, three layers. | `agent`, `chat`, `function` | Auth error: run preflight. |
| 4 | Next code cell | Code under `Step 3` | Claude calls both tools; function middleware audits | Audit rows | Claude asked for the arithmetic; it did not do it. | `[CP-2]`, two audit rows | On quota or auth error stop model calls. |
| 5 | Next code cell | Code under `Step 4` | Session carries the earlier turns | `[CP-1]`, Credit Committee | The session is the memory. | Answer refers back to the packet | A generic answer means the session was not passed. |
| 6 | Next code cell | Code under `Step 5` | Agent middleware short-circuits | `model calls: unchanged` | The model never saw the request. | Refusal text, ledger summary | `CHANGED` means the pattern missed: show it as a lesson. |
| 7 | Next two code cells | Failure injection and negative test | Chat middleware raises `MiddlewareFailure`; Foundry rejects `temperature` | `requests sent: 0`; HTTP 400 | Fail closed versus fail open. | As in the notebook | A different error is not a successful negative test. |

## Room risks and fallback ladder

Steps 1-2 need no model. If Claude is unavailable, show steps 1-3 and say precisely that
no Claude call ran. Use recorded output only with its date and model visible.

## Questions for the room

- Which of your controls belong in chat middleware rather than in the prompt?
- Where would the tool audit rows be stored, and for how long?
- What would you pin before upgrading a beta provider package?

## Evidence and retention

**Accepted on 2026-12-17.** See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

Probe receipts persist under `.artifacts/t17/` (gitignored). No Azure resource is
created. See [cleanup](../../delivery/cleanup.md).
