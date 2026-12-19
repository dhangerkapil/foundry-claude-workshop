---
lab: 47
notebook: 13-agent-framework-and-workflows/47-harness-research-assistant.ipynb
mode: demo-then-hands-on
needs: [Claude small role, Entra ID inference access, agent-framework extra, D01 customer MFG-C-10016, D05 POL-WLT-001]
capacity: {requests_per_learner: 18, max_output_tokens: 700, cold_start: false}
tasks: []
zt: []
last_verified: 2026-12-17
by: claude
---

# 47 - A harness agent with skills: research and portfolio-risk assistant

**Accepted on 2026-12-17.** The corrected session completed the request-cap exercise. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

## Before (T-1)

From the repository root run `python scripts/run_notebooks.py --match 47-harness-research-assistant --timeout 600`.
Pass condition: step 1 prints score `11` and three breaches (`IPS-1 NRVX 20.9`,
`IPS-2 Technology 30.6`, `IPS-3 Cash 2.8`); step 4's audit rows start with `load_skill`
and include `score_concentration`; step 5 returns a `propose_rebalance` approval request
for `NRVX` and, once approved, records `PRP-001` without claiming an order; the capped
run raises `MiddlewareFailure` naming `[47-cap] request ceiling reached` and prints
`requests sent: 1`. The skill inventory check prints
`False`; the `temperature` probe prints `status 400`.

Use the workshop `.venv` kernel with the `agent-framework` extra (exact pins as in
notebook 45). Run notebook 45 first in the same session if the room has not seen it.

## Talk track (under two minutes)

"A harness is a bundle of opinions: memory, planning, web search, shell, helpers. For a
wealth desk we keep the loop and the approval gate and switch the rest off. Skills are
reviewed files the model loads only when it needs them. The numbers stay in code, and
the one tool that proposes a change waits for the advisor."

Avoid saying the assistant gives advice: it prepares research for the advisor
(POL-WLT-001 section 4). Avoid saying an approved proposal places a trade: it only
records a proposal.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook, select workshop kernel | First code cell | Removes key variables; reads D01 | `Quentin Norland` | Synthetic client, real controls. | Two package versions and the client | Install the extra; never the meta-package. |
| 2 | Next code cell | Code under `Step 1` | Local functions only | Score 11 versus three breaches | Diversified and out of mandate at once. | Holdings, score, breaches | Regenerate synthetic data with setup. |
| 3 | Next code cell | Code under `Step 2` | Reads the skills folder | Two names, no scripts | Skills are files a reviewer can read. | Two skills and their files | Run from the repository checkout. |
| 4 | Next code cell | Code under `Step 3` | `create_harness_agent` with features off | Only `propose_rebalance` is `always_require` | Choose each harness feature deliberately. | Six tools, providers list | Auth error: run preflight. |
| 5 | Next code cell | Code under `Step 4` | Claude loads `concentration-risk`, calls tools | `load_skill` audit row | The skill was pulled in on demand. | Score, `[IPS-1]`, `[RN-101]` | No `load_skill` row: model answered from tools only; say so. |
| 6 | Next code cell | Code under `Step 5` | The request and answer share the session from step 4 | The approval request arguments | You are the advisor. Review the proposal before deciding. | `PRP-001` on approval, no order claimed | If there is no request, show `rh.mandate_breaches()` and flag the missing approval. |
| 7 | Next two code cells | Failure injection and inventory check | The capped agent creates its own session. The inventory lookup runs locally. | `capped_agent.create_session()` | The cap stops the second request. | `MiddlewareFailure` naming `47-cap`, `requests sent: 1`, then `False` | An `AgentSession` error means the guard was never reached. Check that `capped_agent.run` receives `session=capped_session`. |
| 8 | Next code cell | Code under `Negative test: a parameter Claude 5.5 rejects` | One Claude request at `max_tokens=16` with `temperature`, own guard (1 request) | `status 400` | Claude 5.5 rejects sampling parameters; check your code. | `status 400 -> ... temperature ...` | Any 2xx is a finding. An auth error is not a 400: run preflight. |

## Room risks and fallback ladder

Steps 1-2 need no model. Model behaviour in steps 4-5 varies: Claude may load both
skills, or propose a target of 9% rather than 10%. Both are fine; the approval gate
and the grounding are what to check. If Claude is unavailable, show steps 1-3 and say
precisely that no Claude call ran. Use recorded output only with its date and model
visible.

## Questions for the room

- Which harness features would your desk turn on, and what control would each need?
- Who reviews a skill before it reaches production, and where is it versioned?
- What should happen to a declined proposal: logged, discarded, escalated?

## Evidence and retention

The 2026-12-17 live attempt failed in the request-cap cell because the capped
agent lacked a session. The offline regression test uses a simulated tool call.
The next run at `15cbece` passed with a session.

Probe receipts persist under `.artifacts/t17/` (gitignored). No Azure resource is
created. See [cleanup](../../delivery/cleanup.md).
