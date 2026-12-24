# 58 - Agent identity and approved-model governance for Claude

**Scenario:** S20, Meridian governed agent estate (with S16 payment maker-checker identities). **Time:** 40 minutes.
**Mode:** live-all for steps 1 to 3 and 5; step 4 is facilitator-led unless learners hold policy rights on their own `fsiws-gov-rg`.
**Needs:** the `small` role on a Claude Haiku 5.5 deployment; Reader on the Foundry resource; for step 4, Resource Policy Contributor on a dedicated `fsiws-gov-rg`. Creates at most one resource group and one Audit policy assignment, neither with a running cost.
**ZT AI cross-references by ID only** (from the research mapping, section 8.6): identity for agents AI_003, AI_017; registry and inventory AI_001, AI_118; model and platform governance AI_069, AI_105. **Earlier checks:** 2026-12-15, partial: built-in policy `aafe3651-cb78-4f68-9f81-e7e41509110f` version 1.0.2 read and the Audit assignment created; steps 1 and 2 run offline.

**[24 December 2026 rehearsal](../../delivery/customer-rehearsal.md) · one authorized attempt on `c2a4ae6`.**
The committee draft omitted a confirmed fact. It left approval rights uncertain
when the step 1 identity check showed that `AGT-016` had **no approval rights**.
Publisher policy was Audit only. It neither granted approval rights nor blocked
a deployment.

## Before (T-1 day)

- Create the room's assignment once, so learners without policy rights can read it back in step 4:
  `az group create --name fsiws-gov-rg --location <region> --tags lab=58`, then run step 4 with `APPLY_POLICY = True`, or `az policy assignment create` with the arguments `agent_governance.assignment_request` prints.
  Pass condition: `az policy assignment show --name fsiws-approved-models-audit --scope /subscriptions/<subscription-id>/resourceGroups/fsiws-gov-rg` shows `"effect": {"value": "Audit"}`.
- Run the notebook once; note the deployment counts in step 3 (they are specific to your Foundry resource) and the token counts in step 5.

## Talk track (2 minutes or less)

Say: "Two separate questions: who is this agent, and which model may it call? Neither answer lives in a prompt."
Avoid: "Azure Policy approves Claude." The built-in policy allows publishers or asset ids; version-level approval is your model inventory's job.

## Run sheet

| # | Where / exact cell | Behind the scenes | Point at and say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- |
| 0 | Setup cell | Removes API key variables; loads `.env` | Entra only, no keys; `APPLY_POLICY = False` by default | The approved model inventory list | Fix preflight |
| 1 | Step 1 | Reads the D07 approver directory | The agent has its own identity and no checker rights; PAYOPS-03 is safe only because notebook 57 denies a maker checking their own payment | `AGT-016: can_make=False can_check=False limit=$0`; one `control` row for PAYOPS-03; no violations | Regenerate data: `python -m fsi_workshop.cli generate-data` |
| 2 | Step 2 | Reads D08 | Every gap is an agent id a human must own | AGT-007 and AGT-022 without Entra Agent ID; AGT-021 and AGT-023 without owner or sponsor; AGT-015 and AGT-023 not in inventory; AGT-021 and AGT-023 on unapproved models | As step 1 |
| 3 | Step 3 | `az cognitiveservices account deployment list` (read only); mirrors the policy rule and the inventory | Publisher allowed is not the same as model approved: older Claude versions pass the policy and fail the inventory | Model, publisher, verdict and count; Claude 5.5 `Compliant` and `approved` | 403: the learner lacks Reader; pair them with someone who has it. Slow `az`: raise the timeout, do not retry in a loop |
| 4 | Step 4 | Reads the assignment back (or creates it with `APPLY_POLICY = True`) | Audit gives evidence without blocking anyone; the helper refuses Deny and shared scopes | `effect=Audit, publishers=['Anthropic', 'OpenAI'], enforcement=Default` | Not found: show the printed command and the facilitator's assignment |
| 5 | Step 5 | One Messages API request under a USD 0.02 `BudgetGuard` with a 1,024-token Haiku output cap | Compare the note with step 1 for missing facts as well as invented IDs. | Nonempty `end_turn` note of at most 150 words. `agent ids in the note that are not in the findings: none` | Correct omitted authority facts from the control row before review. If the call fails, use the tables. |
| 6 | Failure injection | Grants the agent checker rights in a copy; asks for Deny and a shared group | Misconfiguration is caught by a check, not by hope | `violation AGT-016 agent_can_approve`; two `refused` lines | If the Deny request is accepted, stop: the guard is broken |

**Debrief before the failure injection.** Ask: “What can the ID check miss?”
A note can name only valid IDs and still omit a decision-critical fact. Show
`can_check=False` and the zero limit in the original D07 row. Keep the draft
separate from the human correction: “AGT-016 has no payment approval rights.”
Have the committee verify the correction against that row, not the deliberately
altered copy used for the negative test.

## Room risks and fallback ladder

- Policy evaluation runs up to 30 minutes after assignment, and a group with no Foundry resource reports no applicable resources. That is why step 3 mirrors the rule locally; say so.
- Learners may not have Reader on the shared Foundry resource. Fallback: pair, then the facilitator's step 3 output on screen.
- Never let anyone assign Deny at a shared resource group or the subscription in the room.

## Questions for the room

- Who in your bank owns the approved model inventory, and how fast can it approve a new Claude version?
- Which of your agents today run under a person's identity?

## Evidence

- Validation 2026-12-15: the built-in definition was read (mode `Microsoft.CognitiveServices.Data`, parameters `effect`, `allowedPublishers`, `allowedAssetIds`; Audit, Deny and Disabled allowed). The Audit assignment was created at a dedicated `fsiws-gov-rg` (enforcement Default). The rule mirror over the validation resource's deployments found the non-Anthropic, non-OpenAI publishers non-compliant, and older Claude versions compliant with the policy but outside the inventory. 22 unit tests cover the fail-closed checks and the Audit-only guard.
- The [historical validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) records acceptance on 17 December 2026, not approval of the later committee note.
- The management-plane deployment list does not include the `publisher` or `assetId` aliases the policy reads; the mirror uses `model.format` and labels it.
