---
lab: 38
notebook: 11-tools-mcp-and-skills/38-foundry-toolbox-for-claude.ipynb
mode: demo-then-hands-on
needs: [Sonnet role, Entra ID, Foundry toolbox and sandbox permissions, locked hosting extra]
capacity: {max_function_calls: 1, max_output_tokens_per_turn: 600, max_iterations: 3, cold_start: true}
tasks: [TLS-003, TLS-004, TLS-005]
zt: [AI_001, AI_002, AI_170]
last_verified: 2026-12-17
live_status: accepted
by: codex
---

# 38 - Foundry Toolbox for Claude

**Scenario:** S16/S05, Meridian payments operations. **Time:** 45 minutes.
**Accepted on 2026-12-17.** The signed interpreter result matched the local total of 10,968,202 cents. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

## Before (T-1)

Open notebook 38 in the tools, MCP and skills folder after setup. Use the locked
Python 3.13 environment with `foundry`, `agent-framework`, `hosting` and `notebooks`.
Check the [evidence](../../probes/tools-mcp-skills.md) and
[cleanup inventory](../../delivery/cleanup.md) before provisioning.

Before delivery, run
`python scripts/run_notebooks.py --match 38-foundry-toolbox-for-claude` from the
repository root. Pass condition: one of one notebooks succeeds, staging preserves
the default, promotion reads back, the denied fixture makes no MCP call, one
approved interpreter call returns the independently checked signed net movement,
Claude returns measured usage, and the unsupported sampling request returns HTTP 400.
Look for the signed `MERIDIAN_NET_MOVEMENT_CENTS` line. The host normalizes grouping
and converts explicitly labelled USD to cents before comparing with its independent
sum. Stop on a missing label, conflicting amounts or an incorrect sign.
The 17 December 2026 direct MCP check returned the signed amount in text and
only a container ID in `structuredContent`. The SDK wrapper uses `content_only`
to preserve stdout. On failure record the error class, content types, redacted
excerpt and elapsed time. A container ID alone cannot verify the calculation.
Use the source and retained diagnostic evidence for preparation;
an empty runner match or a partial diagnostic is not a pass.

## Talk track (under two minutes)

"A toolbox version fixes the tools our client can discover. Promotion changes the
stable endpoint, while a pinned consumer keeps its tested version. The host grants
one fixed calculation, and we check its result before accepting Claude's explanation."

Avoid saying that endpoint approval metadata enforces authorization, that a model
granted permission, or that a five-posting net movement is an account balance.

## Run sheet

Use the named code-cell heading as the locator if generated navigation changes.

| Where to click | Exact cell heading | Behind the scenes | Point at | Say | Expected result | Fallback |
| --- | --- | --- | --- | --- | --- | --- |
| Open notebook in VS Code and select the workshop kernel | Setup code below prerequisites | Shared Entra credentials and synthetic data loaders | Synthetic-data banner | No token or real endpoint is printed | Public synthetic Meridian banner | Fix preflight; no inference yet |
| Run the staging cell | 1. Stage a toolbox version | Create/reuse immutable versions without promoting the staged revision | Default before and after | Creation and publication are separate operations | default_before equals default_after | Retain exact SDK error; do not use another project's toolbox |
| Run the promotion cell | 2. Promote and verify | toolboxes.update(default_version=...) on the lab's own toolbox | Promoted and pinned versions | Stable names move; pinned URLs remain fixed | Promoted revision read back | Safe stop: control-plane demonstration only |
| Run the discovery and calculation cell | 3. Discover, search and invoke with Claude | Entra-authenticated MCP, search plus a fixed calculation wrapper | Signed cents and the MCP-backed tool-call receipt | A real tool result is stronger than plausible prose | One calculation; checked MERIDIAN_NET_MOVEMENT_CENTS; snapshot_net_movement_cents and measured usage | Inspect the exact failure. Use only a dated retained receipt, labelled recorded; skip live execution if its prerequisite is unresolved |
| Run the deliberate sampling rejection | 4. Failure injection and model-specific negative test | One unsupported sampling field sent through extra_body to Claude 5.5 | HTTP 400 | This is an expected model rejection; no retry loop runs | Expected sampling rejection | A changed result requires re-verification before delivery |

## Facilitation notes

The calculator receives only synthetic signed amounts and fixed code. It has no core
banking credentials. Toolbox approval metadata is not endpoint enforcement; show
the client-side denied-call test before the permitted fixture. Explain the local
host grant honestly rather than calling it a human approval transaction.

The snapshot is the first five posted USD transactions for synthetic account
`MB-ACC-200001`, ordered by booking timestamp and transaction ID. Credits increase
the selected account's movement and debits decrease it. The signed net movement
is for this bounded sample only; it is neither a balance nor a combined total
across accounts. Match the returned cents with the helper's independent sum.

Do not improvise an unlimited agent loop. The reference helper caps requests and
output and disables inference retries. The model estimate excludes the sandbox
session meter; use the evidence's measured tokens and report that limitation.

## Room risks and fallback ladder

Fix an import or credential configuration issue before one bounded rerun. Do not
retry authorization failures repeatedly or widen access to make the demo pass.
If interpreter execution is unavailable, steps 1-2 form the coherent control-plane
stop: state that no Claude-backed sandbox calculation completed. A recorded
failure teaches diagnosis, but cannot stand in for a successful calculation.

## Questions, evidence and retention

- Why can a stable endpoint change while a pinned endpoint stays unchanged?
- Who approves the fixed calculation, and why cannot the model supply code?
- Why is a signed five-posting net movement different from an account balance?

Before delivery, record the UTC date, model, toolbox versions, positive/no-match
search behavior, interpreter result, actual token usage and configured-price
estimate. The model estimate excludes sandbox billing. Retain raw evidence under
ignored `.artifacts/` and use placeholders in public receipts. The known issue
`foundry-toolbox-approval-not-enforced` remains relevant: the trusted client grant
is the enforcement boundary. The cleanup inventory owns the toolbox versions
and interpreter session; no deletion code runs.

All essential output is text. Read the Mermaid diagram's prose equivalent aloud
and make no lesson depend on colour or portal visibility. Finish with the three
knowledge-check questions and retain the toolbox versions for inspection.
