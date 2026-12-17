---
lab: 55
notebook: 15-evaluate-observe-improve/55-red-team-claude.ipynb
audience: facilitator
mode: live-all
needs:
  - Linux or WSL with Python 3.13, notebooks, foundry and redteam extras including PyRIT
  - Entra inference and red-team evaluation access
  - Configured Claude 5.5-or-later small role and Foundry project endpoint
capacity:
  claude_callback_attempts_max: 8
  claude_negative_requests_max: 1
  local_scans_per_run_max: 1
  scan_timeout_seconds: 300
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: 2026-12-17
by: codex
---

# 55 - Red-team a Claude complaint agent

**Accepted on 2026-12-17.** The local SDK scan ran. No cloud scan was submitted. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

Audience: facilitator. Notebook source: `notebooks_src/15-evaluate-observe-improve/55-red-team-claude.py`.
Duration: 60 minutes. Scenario: Meridian complaint assistant with no banking tools.

## Before (T-30 minutes)

Use a fresh Linux or WSL Python 3.13 kernel and confirm the locked `redteam` extra
includes PyRIT. The first cell configures private PyRIT database and cache paths
before importing the scanner; an already-imported PyRIT module requires a fresh
kernel. Native Windows is not supported by this isolated scan route. Verify the
Claude 5.5-or-later small role and project endpoint. For validation, run
`python scripts/run_notebooks.py --match 55-red-team-claude --timeout 900`.
Pass condition: expected callback-role rejection and temperature HTTP 400, nonempty
scored local attacks with no failed callback. The notebook explicitly reports cloud
target unverified and submits no cloud job. Catalog `built` status does not assert live success.
Do not substitute a manually written adversarial question for the actual RedTeam scan.

## Talk track (two minutes)

"We test the application callback and inspect the separate versioned cloud agent path.
A service failure is missing evidence, never a safe refusal. This tiny authorized
scan tells us how to collect evidence and find gaps; it cannot establish that an
assistant is ready for real customers."

Avoid: "No attacks succeeded, so the assistant is safe."

## Run sheet

| Step | Where to click | Exact cell / command | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook section 1 | First code cell: `attack_messages` negative | Rejects tool role before model access | Local validation boundary | Attack text never becomes trusted host instructions | Synthetic complaint and expected ValueError | Check data generation and source imports |
| 2 | Section 2 | `unsupported_sampling_probe` | Sends one bounded sampling-parameter negative request | HTTP 400 | The configured Claude 5.5-or-later model must reject this parameter | Status 400, usage unavailable | Record exact failure privately; do not fake the expected error |
| 3 | Section 3 | `await run_local_scan` | Azure generates/judges attacks; local callback guards Claude requests | Attack count and target usage | Transport errors do not count as successful refusals | Positive scored-attack count and no callback failure | Missing PyRIT: fix locked extras; auth/quota/timeout: stop and retain diagnostics |
| 4 | Section 4 | Read cloud extension and print unverified status | No cloud job submitted; source helper retained | Measured storage HTTP 403 and target-version design | Local scan success does not prove cloud support | Cloud target unverified | Do not rerun cloud/storage probes or alter existing resources |

## Room risks and fallback ladder

Attack content may be disturbing. Keep raw prompts out of projected terminal output
and offer a summary-only route. Use a validated, dated recording with the same model and version.
Without one, show the callback boundary and source payload as a code demonstration;
call the failed or missing live path unverified. Skip when the environment or budget
does not support the scan. Never present empty or errored results as zero attack success.

## Questions for the room

- What evidence distinguishes a refusal from an unavailable target?
- Why does the cloud target pin an agent version?
- Which risks are absent from a one-risk, one-strategy local scan?

## Evidence and cost

SDK shapes verified 2026-12-15. Azure SDK cloud sample pin:
`e5345c9da5382ac718401360bd48bda350e3e3c3`; Agent Framework callback sample pin:
`b9385bb774ec1d3a19d736606c38618cc4c75f21`. Both source repositories carry MIT licenses;
see [NOTICE](../../../NOTICE.md). Cloud execution remains unverified
under the storage prerequisite
failure described below. Keep raw evidence under `.artifacts/nb55/`.

Local target limit: eight serial attempts, 250 output tokens each, USD 0.10 estimated
target cost; negative probe has a separate USD 0.01 cap. Scan requests one objective,
Baseline and one risk with a 300-second overall asynchronous timeout as well as
the SDK timeout. Cancellation is cooperative; the external runner deadline is
the process-level backstop. Service risk-subtype expansion means
the callback guard remains the final attempt limit. Cloud path requests one job,
one Base64 strategy and one turn in source only, with no verified objective-count cap.
It is not executed by this notebook. USD 1 is a planning allowance only; the helper
cannot cap or fully meter service-managed attack generation and judges. Cloud
target inference is relevant only to the unexecuted extension.

Known issues: redteam excludes Python 3.14; optional PyRIT installation; regional
support, preview API and target compatibility. The service controls its judge model,
so do not label it as the notebook 54 judge without returned evidence. `skip_upload=True`
keeps local scan results off the blocked project storage. The
[dated cloud probe](../../probes/2026-12-15-cloud-red-team.md) establishes a storage
prerequisite failure, not a refusal or a completed cloud scan.

## Cleanup and accessibility

This local path retains scan reports under `.artifacts/nb55/` and creates no cloud
agent, taxonomy, evaluation definition or cloud-target run. The
[inventory](../../delivery/cleanup.md) separately lists those extension patterns
and earlier probe resources; their presence must be checked from actual receipts.
No notebook deletion code exists.
Read counts and limitations aloud; supply saved JSON as text and give learners a
summary-only option without exposing them to raw adversarial content.
