---
lab: 41
notebook: 12-knowledge-and-iq/41-foundry-iq-claude-citations.ipynb
mode: demo-then-hands-on
needs:
  - Entra sign-in and a Claude model role
  - Search service with index and knowledge-source permissions
  - D05 current policy documents, excluding evaluation keys
capacity:
  requests_per_run_max: 2
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: 2026-12-17
by: codex
---

# 41 - Foundry IQ evidence to Claude citations

**Accepted on 2026-12-17.** See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

**Live verification:** J434 completed notebook 41 on **2026-12-15**, using Claude
Haiku 5.5, with three native citations and both negative checks passing. The
draft used **1,718 input / 899 output tokens**, a configured-rate estimate of
**USD 0.0006213**. This verifies the preserved source snapshot; it is not a
request-rate benchmark or an all-service invoice. The headings below identify
the code cell immediately following each numbered exercise heading.

## Before (T-30 minutes)

From the repository root, run `fsi-workshop preflight`, then
`python -m fsi_workshop.generate_data --check`. Pass condition: configured Entra
and model checks pass, and deterministic D05 data has no drift. Verify that the
service variables in the [pillar README](../../../12-knowledge-and-iq/README.md)
resolve to the workshop's additive resources. Do not display their actual values.

If the shared resources are not prepared, run the exact
[one-time setup command](../../../12-knowledge-and-iq/README.md#provision-the-shared-services-once)
before the room begins. The 2026-12-15 `eastus2` create route returned HTTP 400
for capacity; `westus` succeeded. Inspect the setup receipt rather than having
every learner retry resource creation.

The tested retrieval API requires `maxOutputDocuments >= 50`. Every returned
reference must pass the permission check; only the first three checked evidence
blocks are sent to Claude. Do not describe the service query as top-three-only.

Run `python scripts/run_notebooks.py --match 41-foundry-iq-claude-citations --timeout 600`.
Required evidence: **1 of 1** live notebook runs succeeds, with the Search
request/response, citation checks, Claude model/version, token usage and cost
estimate retained under `.artifacts/`. J434 supplies this evidence for its
2026-12-15 snapshot; retain it and check source identity before any rerun.
The Claude token-budget guard is $0.25 and at most two requests; Search's standing
charge is separate. Rehearse on the small model tier used for the delivery.

## Talk track (under 2 minutes)

"Search retrieves evidence. Claude explains that evidence and cites it. The
minimal reasoning path does not ask Claude, or any other model, to plan the
knowledge-base query. A source reference is traceability, not permission and
not a guarantee that a policy is current."

Avoid saying that Claude is the Foundry IQ planner, or that a cited answer has
passed a compliance review. The GPT planner extension has a separate model,
configuration and cost; it is outside this minimum path.

## Run sheet

| # | Where to click | Exact cell / command | Behind the scenes | Point at | Say | Expected output (date, model) | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | VS Code notebook, selected workshop kernel | First code cell under `1. Setup` | Shared client resolves Entra credentials and configured model role | Capability status, API version and budget | "The locator is configuration; credentials come from Entra." | A usable client/configuration; no credential or endpoint printed. Verified 2026-12-15 with Haiku 5.5. | Diagnose preflight or package mismatch before sending requests. |
| 2 | Notebook data cell | Code cell under `2. Data and preparation` | Reads D05 manifest/current source files; excludes answer keys | IDs, versions and current status | "These policies and companies are synthetic." | Current-policy records with source IDs; no golden answers | Stop if a key file or superseded version enters the model-visible corpus. |
| 3 | Notebook retrieval cell | Code cell under `3. Retrieve or analyze` | Search KB returns extractive output with minimal reasoning | Reference IDs and returned text | "The evidence exists before Claude writes anything." | A nonempty source-linked extractive result from the configured API | On 403 verify data roles; on schema failure retain exact API error, do not claim fallback is the same path. |
| 4 | Notebook review cell | Code cell under `4. Claude review` | Converts references to `search_result` blocks and calls Claude | Cited text and resolved source IDs | "Every citation must resolve to this request's evidence." | Cited policy draft, recorded model and usage, citation checks passing | Stop after retrieval if the model is unavailable; label generation unexecuted. |
| 5 | Notebook negative cell | Code cell under `5. Negative exercise` | Revalidates returned evidence against an empty allowed-source set, then runs the model-specific unsupported path | PermissionError before generation and the actual model response | "A rejected bad input is a result we can explain." | Local permission rejection and actual HTTP 400 for the live model probe | Unexpected model acceptance is a changed compatibility result; investigate, do not force the expected error. |
| 6 | Notebook evidence cell | Code cell under `6. Evidence` | Separates service execution, token cost, negative tests and omitted extensions | Receipt and human-review caveat | "This receipt states what ran and what did not." | Identifier-free summary; raw receipt stays local | Do not publish the notebook as verified until the receipt is complete. |

## Room risks and fallback ladder

Pause on 429 and retry once after the service-directed delay; never have the
whole room retry together. If live retrieval fails, show a genuine dated
recording and name the recorded model/API. If no recording exists, use a
clearly labelled local conversion exercise and explain that live retrieval was
not demonstrated. The coherent stop point is the inspected extractive result
before generation. Do not deploy an extra planner to disguise a failing minimal
path.

## Questions for the room

1. Can a correct citation refer to the wrong policy version? What check catches it?
2. Which component would change if retrieval needed a GPT planner?
3. Which boundary must enforce permission before Claude sees a source?

## Evidence and known issues

J434's seven code cells completed in **545.62 seconds** with three native
`search_result_location` citations, an actual temperature **HTTP 400** and
pre-model unauthorized-reference rejection. Measured room request rates and
total service-cost allocation remain unmeasured. No task/Zero Trust mapping
is assigned. Consult the
[dated validation ledger](../../probes/knowledge-iq.md),
[compatibility matrix](../../compatibility.md) and
[known issues](../../../config/known-issues.yaml) before delivery. Keep source
IDs readable as text and describe diagram arrows aloud. Resources remain in the
[cleanup inventory](../../delivery/cleanup.md); the lab performs no deletion.

## Primary references

- [Agentic retrieval overview](https://learn.microsoft.com/azure/search/agentic-retrieval-overview)
- [Claude citations](https://platform.claude.com/docs/en/build-with-claude/citations)
- [Primary-source register](../../references.md)
