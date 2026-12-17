---
lab: 49
notebook: 14-hosted-and-voice-agents/49-hardened-hosted-claude.ipynb
mode: core-demo
needs:
  - Existing Foundry project and Claude deployment
  - Entra access and azd with microsoft.foundry
  - New isolated RAI policies and hosted variants
  - D07 synthetic payment records
capacity:
  requests_per_run_max: 4
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: 2026-12-17
by: codex
---

# 49 - Harden a hosted Claude payment reviewer

**Accepted on 2026-12-17.** Enforced egress blocked Application Insights. The lead accepted the stored-response evidence. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

Do not present the source
audit, local tests or deployment submission as an end-to-end pass. The complete
all-in cost is not yet measured; Claude's shared USD 0.50/four-request guard does
not include warm hosted compute or interpreter sessions.

## Before (T-30 minutes)

Run setup and validate the private model configuration. Use the mapped project,
an existing small or Sonnet Claude deployment, and the D07 dataset. Confirm
notebook36's existing hosted agent answers before changing anything.

The implementation source is `src/hosted_agents/fsi-hardened-agent/`. Stage it
with `fsi_workshop.hosted_lab.stage_runtime(model_role=<role>)`; it copies only
the runtime, reviewed `BudgetGuard`/typed configuration helpers, exact dependency
pins, a priced model record and a minimized two-person D07 fixture. No `.env`,
credentials or account settings enter the bundle.

The azd manifest must have an explicit existing-project endpoint. Set these
environment values in the new private stage: `FOUNDRY_PROJECT_ENDPOINT`,
`FSIWS_HOSTED_AGENT_NAME`, `ANTHROPIC_MODEL`, `TOOLBOX_ENDPOINT`, `RAI_POLICY_ID`,
`AZURE_SUBSCRIPTION_ID` and `AZURE_TENANT_ID`. The immutable toolbox must expose
one code interpreter named `meridian_arithmetic` with a `code` string argument.
No arbitrary model-authored code is accepted.

The public driver is `scripts/provision_hosted_lab.py`. It has not yet completed
live validation. It verifies the token tenant and reads the existing project
before cloud writes. Substitute your mapped subscription, resource group and
tenant, then run one bounded step at a time:

```text
python scripts/provision_hosted_lab.py --subscription <subscription-id> --resource-group <resource-group> --tenant <tenant-id> --model-role small --prepare-only
python scripts/provision_hosted_lab.py --subscription <subscription-id> --resource-group <resource-group> --tenant <tenant-id> --model-role small --mode audit
python scripts/provision_hosted_lab.py --subscription <subscription-id> --resource-group <resource-group> --tenant <tenant-id> --model-role small --mode enforced
python scripts/provision_hosted_lab.py --subscription <subscription-id> --resource-group <resource-group> --tenant <tenant-id> --model-role small --mode dangling
```

The default output is `.artifacts/nb49/`; `--output-dir` can select another folder
under this repository's `.artifacts/`. AgentBus runs use `start_job`. The journal
captures exact resource names, role assignment IDs and undo instructions.
The sequence performs these operations:

1. Read and journal the existing RAI policies; create absent, isolated `fsiws-`
   Audit and Enforced policies and a separate versioned toolbox. Read them back.
2. Run the driver as an AgentBus job with `--mode audit`, then `--mode enforced`,
   then `--mode dangling`. Jobs may also use `--mode all` when sufficient time is
   available. Keep `--model-role` identical across the steps.
3. For Audit and Enforced, the driver runs `azd ai project add --project-id
   <project-ARM-id>`, followed by `azd deploy fsiws-nb49-hardened --no-prompt` from
   the variant's new private stage. It creates new content-derived agent names.
4. Grant only each new agent identity account-scope Foundry User, and read the
   exact assignment back. The role ID is
   `53ca6127-db72-4b80-b1b0-d745d6d5456d`; no existing assignment is changed.
5. The dangling-reference negative test uses the SDK because azd may validate
   policy existence before submission. Its policy must be verified absent and
   attached only to that new diagnostic agent. A policy-related HTTP 400 is
   retained as `reference_rejected`, with the date and exact error. It is the
   observed safer behavior, not a fail-open pass. Other failures still stop.
6. Require the toolbox `tools/call`, policy test, paired network results,
   Claude response, new identity readback, original-policy comparison and
   notebook36 regression receipt. Every newly created endpoint is explicitly
   pinned to its just-created version and read back. Save raw data only under
   `.artifacts/`.

Never assign account-wide egress enforcement, edit a shared existing policy,
modify notebook36's runtime, or relabel a 500 as an egress denial. New resources
and the exact undo belong in AgentBus and the cleanup inventory. The parent task
owns publication and the final catalog/compatibility state.

## During

| Step / exact cell | What happens behind the scenes | Point at and say | Expected output | Safe fallback |
| --- | --- | --- | --- | --- |
| Opening configuration cell | Creates a shared USD 0.50/four-request Claude guard | “Compute and interpreter billing remain separate.” | Printed ceiling and request count | Stop if prices or configuration are invalid. |
| 1. `demonstrate_policy_gate` | Host binds D07 record, maker and checker; adversarial cases deny before writes | “The model has no approve or execute tool.” | Five denials, one idempotent synthetic receipt, no money moved | Run this offline section only and label the live route untested. |
| 2. Receipt and identity checks | Requires real azd/live evidence; account role scope must match | “A deployment submission is not a working identity.” | Three owned variants, account-scope role proof | Stop at this boundary if any journal or readback is absent. |
| 3. `FSIWS_RUNTIME_CONFIG`, `FSIWS_TOOLBOX_TEST` | Reads staged pricing without inference, then invokes a fixed tool through the versioned MCP URL | “A tool list is discovery; this separate call is execution.” | One successful tools/call and checked integer output | Show the actual schema/transport error; do not substitute a fake tool result. |
| 4. Fixed egress probes | Same two URLs under Audit, Enforced and dangling policies | “Compare the paired result and exact attachment; a network failure alone proves little.” | Audit reachable; Enforced blocked destination; allowed route still works; dangling readiness denied | Keep policy mode/outcome as unverified if the pair is inconclusive. |
| 5. Live Claude draft and policy test | Uses runtime prices and an 800-token total cap including thinking. Requires `end_turn` and non-empty draft text. The host controls writes | “Draft prose cannot turn into approval.” | Bounded draft and the same five denials remotely | Propagate errors; never mark a draft or synthetic receipt as released. |
| 6. Unsupported sampling | Sends `temperature` on the actual wire to Claude 5.5 | “The typed SDK omits this field, so the test deliberately sends the wire field.” | HTTP 400 | Authentication, quota and transport failures are not this expected error. |

The minimum live path is steps 2-6 after provisioning. Step 1 is the coherent
offline safe stop point. The architecture includes a prose equivalent and every
control outcome has a text label; no explanation depends on color or a screenshot.

**Observed in validation (2026-12-17): Enforced egress also blocks telemetry.**
The Enforced egress policy denies the container's Application Insights
ingestion and live-metrics endpoints. The container log fills with repeated
`Forbidden` errors from `azure.monitor.opentelemetry` (some with a
`JSONDecodeError` traceback), traces never reach Application Insights, and
the noise crowds out the bounded session-log window. These errors are
telemetry only; don't mistake them for a toolbox or model failure. If you
need traces or readable logs, add the Application Insights ingestion endpoint
to the Enforced allowlist; otherwise expect missing traces and noisy logs.

## Why the controls matter

`foundry-toolbox-approval-not-enforced` is an explicit known issue. Approval
metadata cannot block arbitrary tool execution by itself. The host only permits
a fixed operation and owns the separate write gate. The fixture's human-looking
identifiers are synthetic, not authenticated people; a real workflow must bind
those identities in trusted middleware and retain durable approvals.

A successful egress test does not prove Claude deployment-time content filtering.
The RAI policy contains explicit filter configuration, but filtering remains
unverified until its own positive and negative probes pass. A missing policy may
fail open at the platform while the application's readiness check fails closed.

## After

Stop invoking the new agents and review their warm-session usage. Retain the
new agent variants, isolated policies, toolbox/version, new role assignments and
private journal as evidence. No deletion code is supplied. Account-scope grants
must be tracked by exact ID for the cleanup owner. Publish a sanitized date,
model, outcomes, Claude tokens and separate service-cost limitation only after
all required tests and the independent review pass.

Source pins and limitations are in
[the hosted source audit](../../probes/hosted-source-audit.md). The notebook
belongs to [Foundry Agent Service concepts](../../10-foundry-agent-service.md).
