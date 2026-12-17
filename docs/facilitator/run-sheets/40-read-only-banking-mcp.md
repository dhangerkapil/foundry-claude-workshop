---
lab: 40
notebook: 11-tools-mcp-and-skills/40-read-only-banking-mcp.ipynb
mode: demo-then-hands-on
needs: [Claude small role, Entra ID inference access, locked MCP 2.x SDK, D02 fixture]
capacity: {requests_per_learner: 2, max_output_tokens: 664, cold_start: false}
tasks: [TLS-002, TLS-006]
zt: [AI_184, AI_185, AI_186, AI_187]
last_verified: 2026-12-17
by: codex
---

# 40 - Read-only banking MCP

**Accepted on 2026-12-17.** See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

## Before (T-1)

From the repository root run `python scripts/run_notebooks.py --match 40-read-only-banking-mcp --timeout 300`.
Pass condition: one of one notebooks succeeds, the inventory has exactly two read
tools, the denied account and absent write tool fail, seven service audit records
verify, and the Claude request returns a draft followed by an expected HTTP 400.
Live validation J245 passed on 2026-12-15 UTC using the Claude Haiku 5.5 small role
(Hosted on Azure). Inspect the quality caveat below before using the recorded draft.

Use the workshop `.venv` kernel and the locked all-extras environment. MCP 2.x renamed
FastMCP to `MCPServer`; do not downgrade the package to reproduce the old import.

## Talk track (under two minutes)

"The host approves one synthetic account. MCP carries the request; the server enforces
the boundary. Claude gets a small evidence view and drafts text for an investigator."

Avoid saying this is a remotely authenticated banking service or that a real person
approved a real operation. The policy identity is a deterministic PoC fixture, and
the stdio transport trusts the local process owner. Read-only hints are descriptive.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook, select workshop kernel | Code under `1. Load the synthetic fixture` | D02 loader; one account grant | Public synthetic banner | The scope is application state. | One approved account | Check setup and D02 generation. |
| 2 | Next code cell | Code under `2. Run actual MCP discovery` | Child process, initialization, two reads, four denials | Exactly two tools and three rows | A model cannot discover a write tool that does not exist. | All denial flags true | Confirm locked MCP SDK; inspect error, do not widen policy. |
| 3 | Next code cell | Code under `3. Inspect the audit` | Hash verification and rejected self-approval/oversized query | Seven MCP service records | The absent write is rejected and audited at the server boundary. | Seven records; two expected ValueErrors | Inspect receipt JSON and test output; never call altered receipts valid. |
| 4 | Next code cell | Code under `4. Ask Claude` | Entra-authenticated bounded summary | Partial posting sample, usage, and amount ordering | Compare each claim with the tool evidence before using the draft. | J245: 565 input / 326 output tokens; nonempty draft | On auth/quota error stop model calls. A fluent draft can contain a factual error. |
| 5 | Next code cell | Code under `5. Model-specific negative test` | One unsupported sampling request | Expected HTTP 400 | MCP denial and model incompatibility are different controls. | Temperature-specific HTTP 400 | A different error is not a successful negative test. |

## Room risks and fallback ladder

Retry a failed local import only after the first cell finishes. If the model is
unavailable, demonstrate steps 1-3 and state precisely that no Claude inference ran.
Use an earlier executed output only if its date/model are visible and describe it as
recorded evidence. If D02 or MCP cannot initialize, show the source and skip execution;
do not present a mocked dictionary as a real MCP roundtrip.

Steps 1-3 are the safe stop point. The full validation command runs all steps and
fails when cloud credentials, the role mapping or the expected negative test fail.

## Questions for the room

- Where would authenticated caller identity and case authorization enter a remote version?
- Who controls the approval grant and the final audit digest?
- Which claims are impossible from only three recent postings?

## Evidence and retention

J245 passed all cells on 2026-12-15, **05:29:54-05:34:44 UTC** (290.16 seconds).
Claude Haiku 5.5, Hosted on Azure, returned **565 input / 326 output tokens** with
`end_turn` and no cache use. The recorded configured-price estimate was
**USD 0.000219**, not an Azure invoice. The temperature-negative request returned
the expected HTTP 400 without usage; this does not establish zero billing for it.
The per-learner ceiling is USD 0.01 with one 600-token summary and one 64-token-cap
rejected request. Seven MCP records and three direct-negative audit records verified.

The draft incorrectly called the USD 90,454.62 debit the largest sample movement,
although the USD 102,551.89 credit was larger. Point at both amounts and ask the room
to correct that claim. The run establishes the control path, not draft accuracy.

Local receipts persist under `.artifacts/nb40/`; executed notebooks persist
under `.artifacts/executed/`. The context closes the MCP process. No Azure resource is
created. Consult [cleanup](../../delivery/cleanup.md) for ownership and retention.

The run folder also retains `stderr-<id>.log` for subprocess diagnostics. The helper
uses this real file rather than Jupyter's descriptor-less stderr stream, and closes
it after the child transport. If startup fails, inspect that file before retrying.
