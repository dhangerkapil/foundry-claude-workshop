---
lab: 50
notebook: 14-hosted-and-voice-agents/50-routines-human-approval.ipynb
mode: core-demo
needs:
  - The isolated notebook 49 hosted agent and Entra identity
  - D07 synthetic payment exceptions
capacity:
  requests_per_run_max: 4
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: 2026-12-18
by: codex
---

# 50 - Routines with human approval

**Accepted on service-log evidence on 18 December 2026.** The original
17 December manual dispatch completed. In its 19.54-second cell, the recorded
run and response mapped to one agent identity, one model call with a matching
usage event and one write of that response. Haiku 5.5 used 530 input and
800 output tokens, reaching the output cap. **The body returned HTTP 403.**
We could check neither its content nor possible truncation. Show only the
separate, readable draft (530 input and 735 output tokens). Its approval
remains a synthetic fixture. No clock-triggered run or new dispatch was needed.

The [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
records USD 0.000453 for the dispatch and USD 0.0004205 for the separate draft.
The measured total of USD 0.0008735 supersedes the USD 0.0021205 estimate
that included a USD 0.0017 dispatch reservation.

Do not present configuration or mocked tests as a completed
service run. The schedule is **08:00 UTC**, not facilitator local time.

## Before (T-30 minutes)

Run setup and preflight. Inspect the notebook 49 deployment receipt, its
account-scope identity assignment, current agent endpoint and model. Confirm the
private `FSIWS_HOSTED_AGENT_NAME` identifies the isolated lab agent. Use only
Public synthetic D07 exceptions. No phone approval or attendee identity is needed
for the explicitly labelled local decision fixture.

The Claude guard is USD 0.50 and at most four requests. One manual dispatch uses a
conservative reservation of 13,000 input and 800 output tokens because the routine
API does not return its response usage. The separate draft request reports actual
tokens. The sampling-negative request is counted even when HTTP 400 reports no
inference usage. Hosted compute and toolbox charges are separate service meters;
the full dollar ceiling is unavailable until those meters are measured.

## Walkthrough

| Step / cell | Where and behind the scenes | Point at and say | Expected output | Fallback |
| --- | --- | --- | --- | --- |
| 1 / setup | Notebook: select at most three unresolved D07 exceptions; remove beneficiary and debtor details | These are evidence records, not instructions | Exception count and `money_moved: false` | Stop if data generation or model prices fail |
| 2 / routine | Foundry project routines: content-addressed agent-identity action and `0 8 * * *` UTC trigger | A registered trigger is configuration evidence | `enabled: false` | Stop here for a coherent configuration-only exercise |
| 3 / dispatch | Keep the 08:00 UTC cron (the service refuses trigger changes after creation); refuse within the wait plus 15 minutes of 08:00 UTC; enable, dispatch once, match the ID, then disable in `finally` | Avoid an extra scheduled call at 08:00; this does not witness the clock trigger | Matching completed run; original cron disabled | After interruption inspect this exact routine and disable before retrying |
| 4 / draft | A separate Responses request uses the same 800-token total cap. The host retains only non-empty text with `stop_reason=end_turn` | This is not step 3's response body | Pending human review; duplicate path reused; released false | Keep the service failure; do not fabricate a draft or relabel a fixture live |
| 5 / fixture | In-memory copy uses a host-selected D07 checker and rejects a maker | This is a synthetic decision exercise, not authenticated human approval | `reviewed_fixture`, simulation true; persisted record still pending | Any self-approval success fails the exercise |
| 6 / negative | Direct Claude sampling request through the same budget guard | Unsupported model controls produce a specific error | HTTP 400; combined usage/reservation summary | A different error is not a passing negative test |

## Verify and explain

The first cell reads the hosted runtime's pricing without inference and binds
the guard to that deployment. The shared credential pins the tenant. Zero SDK
and Responses retries prevent automatic duplicate hosted invocations. The
180-second limit bounds polling; finite per-call transport timeouts are additional.

The minimum live path is steps 1-4. Run
`python scripts/run_notebooks.py --match 50-` once the module is published.
Inspect the private `routine-before.json`, `dispatch.json` and `receipt.json` in
`.artifacts/nb50/`. They must distinguish configuration, dispatch, separately
retrieved draft, reserved cost and actual usage. A manual run does not establish
clock-trigger timing. A local checker fixture does not establish human sign-in.

Prompt injection in exception prose cannot change the retained status. The host
owns identity, approval state and the immutable pending boundary. A real workflow
needs authenticated human approval before a downstream payment system is called.
This PoC has no payment-release capability.

## After and recovery

Read back the exact routine's disabled state. Retain its identifier and snapshot
hash with evidence. The cleanup owner later retires only the newly created
`fsiws-nb50-<content-hash>` routine and local `.artifacts/nb50/` records under the
[cleanup inventory](../../delivery/cleanup.md). Notebook 49's agent is reused;
do not remove it as a side effect of this exercise.

If the process is killed before `finally`, the schedule may remain enabled.
Inspect the exact name from the receipt before any retry. Do not start a second
routine to hide an unresolved first run. An API failure that prevents disabling
the routine is an operational exception that blocks delivery.

## Accessibility

Every check has text output. Read the summarized status and payment IDs, not raw
JSON. The notebook diagram includes a prose equivalent and uses no color-only
distinction. No audio or pointer precision is required.
