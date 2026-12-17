---
lab: 51
notebook: 14-hosted-and-voice-agents/51-resilient-case-agent.ipynb
mode: extension-demo
needs:
  - Entra sign-in and configured Claude small role
  - Foundry memory access plus Azure OpenAI chat and embedding deployments
  - D03 synthetic AML alerts and persistent local disk
capacity:
  requests_per_run_max: 4
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: null
by: codex
---

# 51 - Resume a durable AML case with qualified memory

**Live validation:** live run pending (T24). Source review and local tests do not establish service behavior.

**Delivery status:** live verification pending. Do not call this extension
verified until the fresh and resumed execution receipts have been reviewed.
Four is the intended number of model-bearing operations: one memory update,
one memory search, one Claude draft capped at 2,048 output tokens on Haiku 5.5 and one small negative request. Service
management and polling calls are additional.

## Before (T-30 minutes)

Run `fsi-workshop preflight` and
`python -m fsi_workshop.generate_data --check` from the repository root.
Verify GPT-5.5-or-later chat and text-embedding-3-large deployment **model families**, access to
the intended project, and the one-hour memory TTL. Deployment aliases do not
prove that a model is supported. The notebook's environment table lists the
prerequisites; do not display their real values.

Run `python scripts/run_notebooks.py --match 51-resilient-case-agent --timeout 600`
with a new `FSI_CASE_RUN`, then repeat with the same value. Pass condition:
**2 of 2** runs pass. The first receipt has three newly completed live stages;
the second has zero. Verify memory extraction/search usage and the Claude
model/version/token receipt separately. The shared $0.50 guard with a maximum
of four requests covers Claude only (the exercise sends at most two);
total service cost remains unmeasured until the returned GPT and embedding
usage is priced. The repeated execution still performs the store readback and
sampling negative probe; zero newly saved stages does not mean zero HTTP calls.
No request-rate measurement is claimed.

## Talk track (under 2 minutes)

"A case file records what happened. Memory makes the next conversation more
convenient. Here GPT processes a small formatting preference, while Claude
drafts the AML review. An uncertain remote request stops replay because it may
already have had an effect."

Avoid saying that memory is authoritative, that a TTL removes Azure resources,
or that this local demonstration survives hosted-container replacement. It
exercises learner-process restart on the same persistent disk, with one writer.

## Run sheet

| # | Where to click | Exact cell / command | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook in the workshop kernel | Code cell under `1. Setup and inspect the case` | Allow-lists D03 evidence and writes a local case file | Synthetic flag and excluded golden answers | "The answer key never enters the prompt." | One case ID and checkpoint count; package version | Stop if the source is not synthetic or its digest changed. |
| 2 | Local recovery cell | Code cell under `2. Reopen after a simulated interruption` | Persists inspection, reconstructs the object and reuses the result | Assertion that the action was not repeated | "Reopening is observable." | `PASS: completed checkpoint reused` | Inspect the file and permissions; do not discard evidence to hide corruption. |
| 3 | Memory cell | Code cell under `3. Extract and recall a qualified memory` | Creates an absent store; verifies existing definition; performs extraction/search | Recall count and 3,600-second TTL | "GPT runs memory; Claude does not." | Nonempty recall; reused flag is false on a fresh run | On 400 inspect model/API error; on 403 inspect roles. Reconcile uncertain operations before retrying. |
| 4 | Draft cell | Code cell under `4. Claude prepares a draft for the BSA officer` | Sends original evidence plus untrusted preference | Source IDs, missing facts and human-review state | "A fluent draft is still a draft." | Nonempty `end_turn` draft, usage, `pending_human_review` | Reconcile an incomplete call or a saved draft missing its stop reason. Preserve the original case. Do not substitute a recording for a service response. |
| 5 | Negative cell | Code cell under `5. Failure injection and model-specific negative test` | Simulates uncertainty locally, then makes a real sampling probe | One local attempt and actual HTTP 400 | "A simulation and a service response are different evidence." | RecoveryRequired blocks replay; temperature rejected by reference Claude | Unexpected acceptance is changed compatibility evidence; investigate. |
| 6 | Receipt cell | Code cell under `6. Retain the evidence` | Writes execution summary with dated case receipts | Three new live stages on first run, zero after replay | "A replay is not fresh validation." | Ignored receipt path, dates/model/usage in raw receipt | Preserve incomplete receipts; redact identifiers before sharing. |

## Room risks and fallback ladder

If memory is unavailable, steps 1-2 are a coherent **local recovery** exercise.
Label memory and Claude as unexecuted. Show a genuine dated receipt as recorded
evidence only if one exists. Do not invent recalled content to replace failure.
On 429 honor the service delay and avoid classroom retry storms. An uncertain
stage is not safe to resubmit; reconcile its operation and preserve the case.

## Questions for the room

1. What failure sits between "the service succeeded" and "the receipt was saved"?
2. Which record is evidence: recalled preference or the original case?
3. What extra guarantees would a hosted durable implementation need?

## Evidence and known issues

Live date, model versions and measured cost are pending. Consult the
[memory source audit](../../probes/memory-source-audit.md),
[compatibility matrix](../../compatibility.md) and
[known issues](../../../config/known-issues.yaml). Hashes detect accidental
changes; they are not signatures. Namespaces do not establish identity. TTL
does not remove the store, deployments or local case file.

All outputs are text. Read the architecture's prose equivalent aloud and use
numbered headings for keyboard navigation. Cleanup remains in the
[inventory](../../delivery/cleanup.md); this notebook never deletes resources.

## Primary references

- [Foundry memory](https://learn.microsoft.com/azure/foundry/agents/concepts/what-is-memory)
- [Primary-source register](../../references.md)
