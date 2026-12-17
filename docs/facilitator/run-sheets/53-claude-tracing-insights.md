---
lab: 53
notebook: 15-evaluate-observe-improve/53-claude-tracing-insights.ipynb
audience: facilitator
mode: live-all
needs:
  - Python 3.13 with notebooks, foundry and telemetry extras
  - Entra access and configured Claude 5.5-or-later small role
  - Verified GPT-5.5-or-later judge and connected Application Insights
capacity:
  claude_requests_per_run_max: 2
  insights_runs_per_run_max: 1
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: 2026-12-17
by: codex
---

# Run sheet 53: Claude tracing and Agent Insights

45 minutes. Core. Business role: Meridian model-risk reviewer. The learner proves a real policy-assistant trace and asks a separate GPT judge to inspect it. A clean local test suite does not prove Azure ingestion or a successful Insights run.

**Verified on 17 December 2026.** All eight cells ran at `29fa31f`. Azure
Monitor returned one root, one chat and one tool span. Agent Insights
analyzed one trace with scheduling disabled. The local guard rejected
Claude as judge, and the service rejected `temperature` with HTTP 400.
This follow-up preserves the earlier failure when polling stopped at
`JobStatus.QUEUED` and the service later reported `TooManyRequests`.

## Before the room

Use the locked Python 3.13 workshop kernel with `notebooks`, `foundry` and `telemetry`. Verify the current Microsoft OpenTelemetry/Anthropic instrumentation versions, Entra sign-in, Claude 5.5-or-later `small` role, GPT-5.5-or-later deployment metadata and the connected Application Insights resource. Set `FSI_JUDGE_DEPLOYMENT`, `FSI_JUDGE_MODEL_ID` and `APP_INSIGHTS_RESOURCE_ID` in ignored local configuration. Keep the real project endpoint and credentials out of shared screens and screenshots.

The learner needs telemetry write/query and agent/monitor-management permissions. The project identity needs model invocation and trace-content access; protected content may require Privileged Monitoring Data Reader. Reuse the connection read-only; if absent, provision dedicated `fsiws-appi` additively before the session and record it in the cleanup inventory. Never modify an existing connection for this lab.

Verify `Microsoft.Insights/Telemetry/Write` for the signed-in exporter on the
connected component. Monitoring Metrics Publisher at component scope supplies
this data permission. Subscription Owner and log read access alone do not.
For HTTP 403, confirm the exporter identity and allowed ingestion network,
allow role propagation, and verify a synthetic span by trace ID before the lab.
Keep the notebook's separate three-span ingestion check for the real run.

The Claude guard covers $0.10 and two requests. In the verified run, Haiku
5.5 used 752 input and 592 output tokens. GPT-5.5 used 23,416 input tokens
(none cached) and 769 output tokens. The combined model estimate was
$0.1405212, including $0.14015 for the judge. The judge and Azure Monitor
fall outside the local guard. Ingestion and retention are billed separately.

Check the judge's spare throughput before starting the room. One analysis can
issue parallel requests. The reference GPT-5.5 deployment now allows 50 RPM
and 50,000 TPM, up from 10 RPM and 10,000 TPM. These are shared limits.
The pinned Insights API offers no concurrency control, so stagger learners'
starts. Allow `queued` and `in_progress` to poll the same run. If it ends in
`TooManyRequests`, retain the failure receipt and check capacity before a
future session. Only a timeout calls for resuming the existing run.

The Microsoft OpenTelemetry distribution creates the provider using its supported
`span_processors` option and an explicitly constructed Entra-authenticated Azure
Monitor exporter. Version 1.6.0 adds console trace export when distro-managed
Azure Monitor export is off, so the notebook enables console output explicitly.
It contains the same selectively redacted synthetic spans as Azure export.
Automatic content capture, logging, metrics and SDK statistics stay disabled.
The isolated actual-SDK wiring check passed with zero network or credential
calls. Verify ingestion and Insights separately on each live run.

## Live sequence

Cell numbers below count executable cells, not Markdown cells.

| Step and exact cell | Where to click | Behind the scenes | Point at and say | Expected output | Fallback |
| --- | --- | --- | --- | --- | --- |
| 1. Code cell 1, Setup | Open notebook 53 and select a fresh workshop kernel | Loads ignored config; verifies GPT model family; prints package versions | Claude is the target; GPT is the judge. Deployment aliases require metadata verification. | `setup: ready` and versions | Stop on missing config; inspect local config without displaying values. |
| 2. Code cell 2, Policy | Run the policy cell | Reads current D05 Code of Conduct; checks synthetic marker and bound | This is generated Public data. The gift rule comes from the source document. | `POL-GRP-001` and policy text | Safe stop: inspect the policy locally without a cloud write. |
| 3. Code cell 3, Export/registration | Run once | Reads App Insights connection; installs Microsoft OTel and Anthropic instrumentation; creates unique metadata-only external registration | Registration does not move the application into Foundry hosting. | Registered; automatic content capture false | If connection/RBAC fails, stop the live path and retain the actual error. No fictional trace replacement. |
| 4. Code cell 4, Claude answer | Run the traced question | Executes the local policy read and one real Claude call under the same trace; attaches selected redacted synthetic content | Automatic capture is off, yet the application deliberately exports selected synthetic content. | Nonempty `end_turn` draft and actual usage with a 1,024-token Haiku cap. Stop before Insights on incomplete output. | 429: pause, inspect quota; do not loop retries or switch to another project's deployment. |
| 5. Code cell 5, Ingestion | Run and allow up to five minutes | Flushes the exporter and queries the exact agent/trace in Azure Monitor | A drained queue is not proof the service ingested the evidence. | Root/chat/tool counts all at least one | Retain the timeout/permission failure. In Foundry's agent tracing view, inspect the private trace ID; do not show identifiers publicly. |
| 6. Code cell 6, Agent Insights | Run once; then inspect the agent's Insights view if desired | Creates a disabled monitor and one idempotent on-demand GPT run; rerunning this cell loads its saved receipt and verifies the remote monitor's target and judge | Suggestions require human assessment. No schedule or automatic fix is enabled. | At least one trace analyzed, actual judge usage | A timeout retains the operation IDs. Rerun only this cell with the same registered agent to resume. A malformed receipt fails closed; do not erase it or rerun registration to work around the error. |
| 7. Code cell 7, Negative probes | Run the two probes | Locally rejects Claude as judge; sends unsupported temperature through extra_body so it reaches the service | A local check is different from an observed HTTP 400. | GPT-family ValueError; actual HTTP 400 identifying temperature | An unrelated HTTP 400 or unexpected acceptance fails validation and requires diagnosis. |
| 8. Code cell 8, Evidence | Run receipt cell | Writes real output/IDs under ignored `.artifacts/evaluate/` | Publish only a redacted summary with actual date, model family and costs. | `nb53.json`, completed | If a prior step failed, retain failure receipts; never label the notebook successful. |

## Questions to draw out

Ask why external registration does not imply hosting, why ingestion checks bind to the actual trace ID, and why no findings cannot prove compliance. Reveal the notebook's collapsed answers after discussion. Ask which trace fields would need privacy approval if the fixture were replaced by customer data; do not perform that replacement.

## Evidence and cleanup handoff

Inspect `.artifacts/evaluate/nb53.json`, the `fsiws-trace-<20-hex-run-id>.json` registration receipt, and its `-insights.json` operation receipt. They contain real identifiers and stay private. Record actual UTC date, Claude/GPT families, Claude tokens/estimate, judge tokens/cost where supplied, complete operation counts and the HTTP 400 outcome in the T19 review. The trace is one real request, not statistical coverage of policy quality.

The workshop owner reviews the exact unique registration, disabled monitor, on-demand run and telemetry retention through [cleanup](../../delivery/cleanup.md). No deletion runs from the notebook. If `fsiws-appi` was newly provisioned, record that resource and its linked workspace separately. Existing connections remain unchanged.

For T24 automation: `python scripts/run_notebooks.py --match 53-claude-tracing-insights --timeout 1200`. All required service failures exit nonzero. Read counts/status aloud; the Mermaid diagram has a full prose equivalent and no conclusion depends on colour.
