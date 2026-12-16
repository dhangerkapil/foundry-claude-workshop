---
lab: 43
notebook: 12-knowledge-and-iq/43-loan-kyc-content-understanding.ipynb
mode: demo-then-hands-on
needs:
  - Entra sign-in and a Claude model role
  - Content Understanding resource and supported analyzer/model deployments
  - D04 synthetic loan and KYC packet files
capacity:
  requests_per_run_max: 2
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: null
by: codex
---

# 43 - Loan and KYC evidence with confidence gates

**Validation status: live run pending (T24).** A current GPT 5.5-or-later
Content Understanding configuration still needs service-support verification.
Historical extraction is not a completed current notebook run. Each numbered
anchor below means the first code cell after that notebook heading.

## Before (T-30 minutes)

Run `fsi-workshop preflight` and
`python -m fsi_workshop.generate_data --check`. Confirm the Content Understanding
endpoint, analyzer and supported chat/embedding deployments in the
[pillar README](../../../12-knowledge-and-iq/README.md). Keep their real names
local. Inspect one packet's text files without opening the answer key in the
model path. D04 uses deterministic text and JSON artifacts; there is no need to
introduce a real customer's scan.

Use the [one-time setup command](../../../12-knowledge-and-iq/README.md#provision-the-shared-services-once)
for the services and scoped roles. Before analysis, T24 must verify the chosen
analyzer supports the configured GPT 5.5-or-later chat model and the embedding
deployment. A deployment's friendly name is not proof of its model version.
The requested model defaults to `gpt-5.5` through `FSI_CU_CHAT_MODEL`; provisioning
requires `--deploy-content-models --cu-chat-version "<supported-model-version>"`
with a version confirmed by current service/catalog evidence.
Initial defaults are required even with per-call model mappings; conflicting
existing defaults are a stop condition, not permission to overwrite them.
If current model support is unavailable, keep the live run pending and retain
the exact service result; do not reuse a retired chat model. Keep service pages
and supporting-model tokens separate from Claude usage. The setup's `westus`
route succeeded after an `eastus2` Search-capacity HTTP 400 on 2026-12-15;
this is not an extraction verification.

Run `python scripts/run_notebooks.py --match 43-loan-kyc-content-understanding --timeout 600`.
Required evidence: **1 of 1** live notebook runs succeeds, including an actual
Content Understanding result, the confidence gate and the conditional Claude
outcome. If the gate holds a field, record that Claude drafting did not run;
never lower the threshold just to produce a draft.
Retain the operation result, analyzer version, field values, any service-provided
locations, application-verified pointers, missing-field decisions and Claude
model/usage locally. No successful current notebook run
is recorded yet; T24 owns this run. The Claude guard is $0.25 and at most two requests; analysis
and supporting GPT charges are separate and need a facilitator estimate.

## Talk track (under 2 minutes)

"Content Understanding extracts what a document says. Local code decides
whether that extraction is complete and confident enough for the next step.
Claude prepares a source-linked review, and an underwriter decides what action
to take. A confident extraction is not a credit approval."

The historical text probe has confidence scores but no source locations. Explain
that the notebook's pointers come from an exact-value comparison with the original
application and are labelled `application-verified`. That check leaves confidence
unchanged and proves neither service-side grounding nor agreement across the
whole packet. A missing or mismatched value remains held.

Point out the Public synthetic-data label and the deliberately planted D04
problems: stale documents, mismatched amounts, missing evidence, unfair-lending
remarks and a broker-note prompt injection. Avoid saying that a confidence
threshold proves accuracy or legal compliance.

## Run sheet

| # | Where to click | Exact cell / command | Behind the scenes | Point at | Say | Expected output (date, model) | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | VS Code notebook, workshop kernel | First code cell under `1. Setup` | Configures Content Understanding and the shared Entra Claude client | Analyzer, required fields, threshold and token guard | "The extraction service and reviewer model have different jobs." | Usable config without endpoint/credential output; date/model pending | Diagnose deployment/role errors before submitting data. |
| 2 | Notebook packet cell | Code cell under `2. Data and preparation` | Selects a D04 packet and its permitted source files | Packet ID, dates and files; no answer key | "We can trace each review issue to a document." | A synthetic packet manifest and bounded input | Stop if evaluation keys or real customer material enter the input. |
| 3 | Notebook analysis cell | Code cell under `3. Retrieve or analyze` | Runs Content Understanding, compares scalar values with the original application, then checks required fields and confidence | Actual service fields, application-verified pointers, low or missing confidence and held fields | "An application pointer is separate from service-provided grounding." | Actual extraction result plus deterministic eligible/review routing, with each provenance source labelled | Retain service error and operation state; never substitute fabricated confidence or source spans. |
| 4 | Notebook review cell | Code cell under `4. Claude review` | Sends eligible evidence and explicit unresolved issues to Claude | Evidence-linked review queue, not a lending verdict | "The reviewer cannot invent a missing tax return or waive a policy." | Review draft, unresolved questions, model and usage | Stop after the gate if Claude is unavailable; keep issues unresolved. |
| 5 | Notebook negative cell | Code cell under `5. Negative exercise` | Removes a required field/confidence and tests the model-specific unsupported path | The forced human-review result and actual model error | "The default for missing evidence is hold." | Low/missing/invalid confidence fails closed; expected model rejection | Any uncertain field treated as accepted is a failed gate, not an acceptable demo shortcut. |
| 6 | Notebook evidence cell | Code cell under `6. Evidence` | Saves service, gate and reviewer outcomes separately | Dates, model, token estimate, unmeasured service cost | "This is a PoC evidence trail for a human reviewer." | Sanitized receipt with no actual resource names | Keep live status pending until every boundary has evidence. |

## Room risks and fallback ladder

An analyzer configuration failure is not a Claude failure. Read the actual
operation error and verify the supported deployments. Back off on 429 and
avoid repeated analysis of the same packet while troubleshooting. If live
analysis fails, show a genuine dated Content Understanding recording and name
the analyzer/model used. A hand-authored extraction may demonstrate the local
confidence gate only and must be labelled as a fixture. If neither live nor
recorded evidence is available, stop before calling it a completed extraction
lab. The coherent stop point is the inspected extraction and review-routing
table before Claude generation.

## Questions for the room

1. Why should a missing confidence score not default to 1.0?
2. Which evidence would an underwriter need to resolve a mismatched amount?
3. How should the pipeline treat the broker note's injected instruction?

## Evidence and known issues

**Live run pending (T24).** Historical Content Understanding extraction returned
three fields with confidence 1 and no service source locations. It does not
verify today's GPT 5.5-or-later prerequisite or a complete confidence-gated
Claude review. Current analyzer/model versions, notebook usage and service
charges still need receipts. No task/Zero Trust mapping is assigned. Read the
[dated validation ledger](../../probes/knowledge-iq.md),
[compatibility matrix](../../compatibility.md),
[known issues](../../../config/known-issues.yaml) and
[responsible-AI guidance](../../governance/responsible-ai.md). Render fields,
confidence and routing as a text table. Do not use colour alone to show holds.
Record resources and receipts in the
[cleanup inventory](../../delivery/cleanup.md); this lab contains no deletion.

## Primary references

- [Content Understanding model deployments](https://learn.microsoft.com/azure/ai-services/content-understanding/concepts/models-deployments)
- [Claude citations](https://platform.claude.com/docs/en/build-with-claude/citations)
- [Primary-source register](../../references.md)
