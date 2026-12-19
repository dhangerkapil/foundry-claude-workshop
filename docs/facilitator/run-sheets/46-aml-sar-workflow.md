---
lab: 46
notebook: 13-agent-framework-and-workflows/46-aml-sar-workflow.ipynb
mode: demo-then-hands-on
needs: [Claude small role, Entra ID inference access, agent-framework extra, D03 AML dataset]
capacity: {requests_per_learner: 4, max_output_tokens: 500, cold_start: false}
tasks: []
zt: []
last_verified: 2026-12-17
by: claude
---

# 46 - AML alert to SAR draft: a workflow with a human decision and checkpoints

## Before (T-1)

From the repository root run `python scripts/run_notebooks.py --match 46-aml-sar-workflow --timeout 600`.
Pass condition: the template run stops in `IDLE_WITH_PENDING_REQUESTS` with request
`review-AML-2026-5001`, the resume from a new workflow object prints
`released_to_case_file`, the Claude draft shows grounding `ok`, the analyst approval
prints `refused`, the return prints `returned_for_rework`, both failure cells print
their expected text, and the `temperature` probe prints `status 400`. Offline coverage: `pytest tests/unit/test_aml_workflow.py` (7 tests).

Use the workshop `.venv` kernel with the `agent-framework` extra. Never install the
`agent-framework` meta-package.

## Talk track (under two minutes)

"The facts are code, the prose is Claude, the decision is a person. The workflow stops
and writes a checkpoint when it needs the investigator, and anyone with the right
authority can pick it up later, on another machine."

Do not say the workflow files a SAR, or that the grounding check proves the narrative
is correct. It proves only that every cited transaction exists in the evidence.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook, select workshop kernel | First code cell | D03 alert, typology and transactions; no model | Required level `bsa_officer` | The approval level comes from data, not from the model. | Four facts, total $76,750.00 | Regenerate synthetic data with setup. |
| 2 | Next code cell | Code under `Step 1` | Workflow runs three executors, pauses at `request_info`, writes JSON checkpoints | `IDLE_WITH_PENDING_REQUESTS` | The run is waiting, not hung. | Request `review-AML-2026-5001`, grounding `ok`, a checkpoint id | Check the extra is installed; delete `.artifacts/46-aml-sar/`. |
| 3 | Next code cell | Code under `Step 2` | New workflow object restores the checkpoint and receives the decision | `released_to_case_file` | Nothing in memory was reused. | Status released, by `bsa_officer` | A response for an unknown id raises `ValueError`. |
| 4 | Next code cell | Code under `Step 3` | One Claude call through the budget chat middleware | Bracketed transaction ids, grounding | Claude writes from the evidence pack only. | Narrative, grounding `ok`, ledger summary | On auth or quota error stop model calls; steps 1-2 already showed the pattern. |
| 5 | Next code cell | Code under `Step 4` | Two resumes from the same checkpoint | `refused` then `returned_for_rework` | The authority rule is code. | Note `analyst cannot approve; bsa_officer required.` | If approved, the D03 approval level changed: stop and check data. |
| 6 | Next two code cells | Failure injection and negative test | Grounding check; unknown request id | `TXN-26-999999` | Invented evidence cannot be released. | `refused`; `ValueError ... unknown request ID` | A different error is not a successful negative test. |
| 7 | Next code cell | Code under `Negative test: a parameter Claude 5.5 rejects` | One Claude request at `max_tokens=16` with `temperature`, own guard (1 request) | `status 400` | Claude 5.5 rejects sampling parameters; check your code. | `status 400 -> ... temperature ...` | Any 2xx is a finding. An auth error is not a 400: run preflight. |

## Room risks and fallback ladder

Steps 1-2 need no model and are the safe stop point. If Claude is unavailable, show
steps 1-2 and say precisely that no Claude draft ran. Use recorded output only with its
date and model visible. If the grounding check reports unknown ids on the live draft,
that is a real model error worth showing: point at the refused approval.

## Questions for the room

- Who in your bank may approve a SAR recommendation, and where is that rule enforced today?
- What must be stored with a checkpoint, and who may read it?
- What would a second human gate (senior analyst, then BSA officer) look like?

## Evidence and retention

**Accepted on 2026-12-17.** See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

Checkpoints persist under `.artifacts/46-aml-sar/` and probe receipts under
`.artifacts/t17/` (both gitignored). No Azure resource is created. See
[cleanup](../../delivery/cleanup.md).
