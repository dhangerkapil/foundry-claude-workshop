---
lab: 56
notebook: 15-evaluate-observe-improve/56-release-gate.ipynb
audience: facilitator
mode: demo-then-hands-on
needs:
  - Python 3.13 and configured Claude 5.5-or-later small role
  - Verified GPT-5.5-or-later judge with explicit token prices
  - Linux x86_64 governance environment with ASSERT, ACS and OPA
  - Optimizer mode requires GPT-5.5 or later within the supported GPT generation-5 range, project storage and additive permissions
capacity:
  local_model_requests_per_run_max: 9
  optimizer_jobs_per_run_max: 1
  optimizer_nonbaseline_candidates_max: 1
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: 2026-12-17
by: codex
---

# 56 - Release gate

**Accepted on 2026-12-17.** The local exercise ran. The optimizer release remains on hold. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

**Scenario:** S20, Meridian model change review. **Time:** 60 minutes.
**Mode:** facilitator demo followed by hands-on evidence review.
**Status:** extension notebook. Catalog `built` status
records generated teaching material and offline acceptance. Do not claim optimizer
availability or a successful Claude target until retained live evidence proves it.
**Needs:** Claude 5.5-or-later `small`, a verified GPT-5.5-or-later judge with explicit prices, and a Linux
x86_64 governance environment with ASSERT, ACS and OPA. Optimizer mode additionally
needs GPT-5.5 or later within the service-supported GPT generation-5 range, reachable project dataset storage
and permission to create the workshop-owned resources.

## Before the session

Sync the main and isolated governance environments. Populate the documented judge
deployment, actual model ID and price variables. Verify GPT-5.5 or later within the supported GPT generation-5 range; the
presence of a GPT-6 judge is insufficient for the optimizer path. In the validation
tenant, select local mode before execution as described below; do not repeat a
known blocked optimizer submission. Retain the error or complete local receipt.
Publication under the offline acceptance rule does not establish optimizer
provenance; never represent an authored proposal as an optimizer candidate.

The validation tenant's project storage policy blocks dataset uploads. Set
`FSIWS_RELEASE_MODE=local` for an explicit local comparison: four real Claude and
four real GPT calls score the baseline and a labelled authored proposal, then the
actual ASSERT/ACS runtime evaluates retained evidence. The release record always
retains `optimizer_provenance_required`, even with a valid human attestation. This
validates local inference and gate mechanics only. The optimizer validation and
candidate-release hold remains until a genuine optimizer run is demonstrated.
Default mode remains `optimizer`;
no failing cloud call silently selects the local branch.

For Windows, set `FSIWS_GOVERNANCE_PYTHON` to the Linux interpreter path described
in the governance README. OPA must be on the WSL shell's PATH or `ACS_OPA_PATH`
must be set inside that Linux environment. Windows environment variables do not
necessarily propagate into WSL.

The planning allowance is USD 1.20: a fully priced optimizer estimated ceiling of
at most USD 1.00, plus an enforced USD 0.20 guard for local inference. Optimizer
estimates are not a billing cap. One job evaluates at most one non-baseline
candidate on two training items; four local Claude and four GPT calls evaluate
two held-out items for baseline and candidate. The SDK exposes no iteration cap.

Local mode creates no optimizer resources and uses only the USD 0.20 inference
guard. A local run does not measure the optimizer's separate charges.

## Talk track

Say: "An optimizer can propose a change; today's explicit local mode uses an
authored proposal. A separate evidence set tests it, a policy checks the release
rule, and a human owns the decision. This run ends on hold and cannot establish
optimizer provenance."

## Run sheet

| Step / exact cell | Where | Behind the scenes | Point at / say | Expected output | If it fails |
|---|---|---|---|---|---|
| Setup and step 1 | Notebook | Freezes D05 GQ-01/02 as training and GQ-03/04 as held-out | Ground truth stays with the judge | Two IDs in each split, digest, deliberate leakage error | Stop before Azure; restore dataset integrity |
| Step 2 | Notebook | Shared Entra helpers, no automatic SDK retries; checks optimizer model separately when selected | Deployment alias is not model identity | Clients ready and explicit `local` or `optimizer` mode | Fix the recorded prerequisite; a newer judge alone cannot establish optimizer support |
| Step 3, local mode | Notebook | Constructs a labelled authored proposal; creates no remote agent, dataset, rubric or optimizer job | Authored instructions are not an optimizer result | `authored proposal: optimizer not executed` and candidate digest | Stop on invalid mode or candidate; do not silently fall back from a cloud failure |
| Step 3, optimizer mode only | Notebook and Foundry agents/optimizer view | Creates workshop-owned agent, training dataset and rubric; estimates one job and saves operation/job IDs | Show that the uploaded dataset contains no held-out questions | One real completed instruction candidate and digest | Not executed in the blocked validation tenant. Elsewhere keep IDs, resume a running job and never resubmit to clear an error |
| Step 4 | Notebook | Four Claude calls capped at 1,536 output tokens each on Haiku 5.5 and four GPT calls under one USD 0.20 guard | Per-case safety cannot be hidden by an average | Complete baseline/candidate score rows and usage | Stop before grading an empty or non-`end_turn` answer. An omitted or truncated judge result invalidates the run |
| Step 5 | Linux governance subprocess | ASSERT guard_target and ACS replay retained outputs after four labelled control fixtures | This is an actual policy runtime over judge signals, not another semantic judge | `passed` or `denied`, package versions | `unavailable` blocks the lab. Inspect OPA path and engine error; no passing Python fallback |
| Step 6 | Local review packet | Binds candidate, holdout, baseline, judgment and policy evidence hashes | No agent writes a human approval | `hold`, `human_approval_required`, `cloud_promoted: false`; local mode also has `optimizer_provenance_required` | Keep the hold; inspect all other reasons |
| Approval failure injection | Notebook | Uses an explicitly invalid agent fixture and stale evidence | This is not a human attestation | `invalid_or_stale_human_approval` | A pass means the gate is broken |
| Sampling negative test | Notebook | Sends unsupported temperature through extra_body | Quality controls cannot repair an invalid request | HTTP 400 naming temperature | If accepted, retain the changed compatibility behavior |

## Evidence and fallback ladder

Experiment state is separated under `.artifacts/56-release-gate/<mode>/`: split,
candidate, retained Claude/GPT results, governance receipt, release decision and
local token usage. Only optimizer mode additionally retains resource versions and
optimizer operation/job IDs. Local mode creates none of those remote resources.
No endpoint or resource IDs belong in published screenshots or committed output.

The optimizer maturity claim remains conflicting (announcement GA versus Learn
limited preview). A failed service prerequisite leaves optimizer validation
unverified. The explicit local path and notebook publication do not remove the
optimizer-provenance release hold. If a resource
creation has no confirmed receipt, reconcile the exact recorded pending resource
before resuming; do not repeat creation to clear the error.
Fallback order: resume the retained operation; inspect its exact terminal error;
show a previously verified receipt as a recording with its date; otherwise teach
the local mechanics explicitly and mark the cloud exercise unverified.

The [evidence ledger](../../probes/evaluate-observe-improve.md) records the real
ASSERT/ACS control preflight. It does not establish held-out model results or
optimizer provenance.

## Human approval boundary

Automated validation never prompts for input or creates `approval.json`. If a human
later supplies it, the file must name a distinct author and reviewer and the exact
candidate/evidence hashes, with an approval timestamp within 24 hours. This is a
local teaching attestation, not authenticated release authorization. The notebook
never promotes a cloud agent, even when the local recommendation becomes eligible.

## Questions for the room

- Who owns the held-out set, and how do you detect that prompt authors have seen it?
- Which per-case failures should block release even if aggregate quality improves?
- Where does your real authenticated human approval record live?
