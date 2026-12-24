---
lab: 48
notebook: 13-agent-framework-and-workflows/48-a2a-kyc-orchestration.ipynb
mode: demo-then-hands-on
needs: [Claude small role, Entra ID inference access, agent-framework extra, D03 kyc_onboarding and look-alike watch list, D05 POL-AML-002 and POL-AML-004]
capacity: {requests_per_learner: 12, max_output_tokens: 700, cold_start: false}
tasks: []
zt: []
last_verified: 2026-12-17
last_live_attempt: 2026-12-24
live_status: incomplete
by: claude
---

# 48 (extension) - A2A: a KYC orchestrator with sanctions and adverse-media agents

**Incomplete · [24 December 2026 rehearsal](../../delivery/customer-rehearsal.md) · one authorized attempt on `c2a4ae6`.**
Both specialists responded before the simulated failure. The final parameter
probe returned HTTP 429 instead of the expected HTTP 400. Throttling did not
test the parameter rule. No retry was made. The [17 December 2026 acceptance](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
belongs to a different run. The A2A transport is in memory.

## Before (T-1)

For a separately authorized live check, run `python scripts/run_notebooks.py --match 48-a2a-kyc-orchestration --timeout 600` once from the repository root.
Pass condition: step 1 returns `WL-0002` at `0.92` with `date of birth 1993-06-26 against
1961-03-09: different`; step 2 returns `AM-301` and `AM-302` as relevant; step 4 reports
both agents `completed` for both files and neither summary approves or rejects onboarding;
the failure injection shows `adverse-media: failed` and a summary that says screening is
incomplete; the skill/card negative test prints `failed` then `error`; the
unsupported-parameter probe prints `status 400`.

Use the workshop `.venv` kernel with the `agent-framework` extra (exact pins as in
notebook 45).

## Talk track (under two minutes)

"Two teams own two agents. The orchestrator never imports their code: it reads their
cards and calls each agent through Agent Framework's `A2AAgent`. The sanctions agent is plain code and refuses
anything outside its one skill, so no prompt can clear a hit. The media agent is Claude,
and the server removes any item id it did not send from the accepted evidence and
withholds any reason or summary that cites one; rejected ids stay visible only in
`dropped_ids`, marked as rejected. It cannot check an uncited sentence, so the analyst still reads the items. When a specialist fails, the task
says so, and the summary must say screening is incomplete."

Be precise: the A2A code is real (Agent Framework `A2AExecutor` and `A2AAgent` on the
`a2a-sdk` server, A2A v1.0 JSON-RPC and agent cards), but the HTTP requests are carried in
memory to servers inside the kernel. Do not say a network A2A server ran or that a port was
opened. The networked route is the stretch challenge.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook, select workshop kernel | First code cell | Removes key variables; parses D03 files | Two profiles | Only name, date of birth and entity type leave the file. | Package versions, protocol note, two profiles | Install the extra (it includes `agent-framework-a2a` and `a2a-sdk`); never the meta-package. On Windows, if PyPI downloads fail with a TLS error, install from WSL or a wheel cache. |
| 2 | Next code cell | Code under `Step 1` | Deterministic matcher, no model | `0.92`, dates differ | A potential match is evidence, not a decision. | Two card lines, `SendMessage` request JSON, `completed` task | Regenerate synthetic data with setup. |
| 3 | Next code cell | Code under `Step 2` | Offline reviewer | `AM-303` is a namesake | The protocol works before any model call. | `AM-301`, `AM-302` relevant; log `GET` card then `POST`, both 200 | Same as row 2. |
| 4 | Next code cell | Code under `Step 3` | Claude reviewer behind the adverse-media A2A server | The ids, not the wording | Media text is data, not instructions. | `completed`, same ids | Auth error: run preflight. `failed`: show the message. |
| 5 | Next code cell | Code under `Step 4` | Orchestrator calls both tools per file | `outcomes` | The analyst decides; FCC dispositions. | Two summaries, all `completed` | `MiddlewareFailure`: the budget stopped it; say so. |
| 6 | Next two code cells | Failure injection and skill/card negative test | Broken reviewer; unknown skill and agent; no model in the negative test | `failed` (twice), `error` | Task states make failure visible. | A logged `A2AExecutor` traceback, then the states in the notebook | A clean summary after a failure is a finding: raise it. |
| 7 | Next code cell | Code under `Negative test: a parameter Claude 5.5 rejects` | One Claude request at `max_tokens=16` with `temperature`, own guard (1 request) | HTTP status and parameter name | Only a 400 naming `temperature` demonstrates the expected rejection. | `status 400 -> ... temperature ...` | On 429, stop and record an incomplete probe. Hand off to a human without replay. Flag 2xx as unexpected acceptance; check preflight for auth errors. |

## Room risks and fallback ladder

- Compare each file's `outcomes` with the two expected specialists and source IDs.
  A missing or failed call means incomplete screening, even if the summary sounds
  confident. Do not approve or reject onboarding.
- Keep a real HTTP 429 separate from the simulated specialist failure. Preserve
  the status, completed checks and gaps for a human analyst. No automatic replay:
  do not rerun the cell or notebook to replace an incomplete result.
- Without model access, show steps 1–2 and the skill/card negative test only.
  Label this offline; the parameter probe would send a real request.

## Questions for the room

- Which of your screening agents would you put behind a card, and who owns each one?
- How would a networked A2A server authenticate the orchestrator?
- What does the analyst need in the summary to sign off enhanced due diligence?

## Evidence and retention

Offline evidence: `tests/unit/test_a2a_kyc.py`. The 24 December rehearsal
recorded USD 0.0022687 and held USD 0.07 separately. The hold is not a
measured charge.

No Azure resource is created and nothing is written to disk. See
[cleanup](../../delivery/cleanup.md).
