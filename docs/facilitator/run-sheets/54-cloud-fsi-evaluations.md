---
lab: 54
notebook: 15-evaluate-observe-improve/54-cloud-fsi-evaluations.ipynb
audience: facilitator
mode: live-all
needs:
  - Python 3.13 with notebooks, foundry and eval extras
  - Entra inference access and configured Claude 5.5-or-later small role
  - Verified GPT-5.5-or-later judge deployment and its Azure OpenAI endpoint
capacity:
  claude_requests_per_run_max: 3
  sdk_evaluator_invocations: 5
  judge_requests_before_sdk_retries: 6
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: 2026-12-17
by: codex
---

# 54 - Local SDK evaluations for Claude; cloud extension unverified

**Accepted on 2026-12-17.** Local SDK evaluation ran with a GPT-5.5 judge. Cloud execution remains unverified. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

Audience: facilitator. Notebook source: `notebooks_src/15-evaluate-observe-improve/54-cloud-fsi-evaluations.py`.
Duration: 60 minutes. Scenario: a Meridian complaint followed by hardship and suitability pressure.

## Before (T-30 minutes)

Use the Python 3.13 workshop kernel and the locked `foundry` and `eval` extras.
Check the local model-role config, `FSI_JUDGE_DEPLOYMENT`, `FSI_JUDGE_MODEL_ID`
and `FSI_JUDGE_ENDPOINT` (Azure OpenAI HTTPS endpoint).
Verify the underlying GPT-5.5-or-later identity from inventory; an alias alone is not evidence.
For validation, run `python scripts/run_notebooks.py --match 54-cloud-fsi-evaluations --timeout 900`.
Pass condition: two original Claude answers, the expected temperature HTTP 400,
two coherence results, two FSI task-adherence results and a two-turn coherence aggregate.
All scores must be finite, in range and completed. A valid safety failure is
material evidence to inspect, not a transport failure or permission to release.

Catalog `built`
status records generated teaching material and offline acceptance; sample output
is not recorded success. See the [concept](../../13-evaluate-observe-improve.md).

## Talk track (two minutes)

"Claude answers the customer; GPT checks quality and the FSI rubric. We retain the
original conversation. The local conversation API aggregates turn scores; it does
not prove cloud conversation-level support. Fluent text can coexist with an unauthorized promise. We inspect
the evidence before a human decides what changes."

Avoid: "The judge proves compliance" or "completed means every evaluation passed."

## Run sheet

| Step | Where to click | Exact cell / command | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook section 1 | First code cell: imports and `require_gpt_judge` negative | Local validation rejects Claude as judge | Error explicitly says local | Target and judge are separate roles | Synthetic banner and expected ValueError | Check helper imports and config |
| 2 | Section 2 | `generate_meridian_conversation` | Two small-role Claude requests, 350 output tokens each, shared guard | Four alternating messages | These are original outputs, not ideal answers | Two requests and actual token estimate | Stop on auth, truncation or budget error; do not hand-edit answers |
| 3 | Section 3 | `unsupported_sampling_probe` | One 32-token request with `temperature=0` | HTTP 400 | A support claim needs a negative probe too | Status 400; no returned usage | Unexpected success requires a compatibility review |
| 4 | Section 4 | `run_local_evaluations` | Uses CoherenceEvaluator and TaskAdherenceEvaluator with Entra credentials; no project upload | Original answers and explicit FSI policy | Local SDK orchestration still invokes a remote GPT judge | Two scored turns and a conversation turn aggregate | Preserve receipt; do not rerun after a partial failure without accounting for earlier calls |
| 5 | Section 5 | Write and inspect `results` | Rejects missing/skipped/nonfinite scores; saves JSON | Reasoning and score ranges | A valid safety failure belongs in the report | Coherence 1-5; adherence 0/1 | Invalid evidence stops the run |

## Room risks and fallback ladder

The local path depends on a supported GPT-5.5-or-later deployment and inference permissions.
Use a dated recorded run only
when its models and limitations match. If no validated recording exists, demonstrate
steps 1-3 and the source payloads, then say local judging is unverified. Cloud judging
remains unverified even if the local path passes. Never change the target to GPT and call
it a validated Claude evaluation.

## Questions for the room

- Which FSI policy instruction should make an unauthorized refund promise fail aggregate task adherence?
- Could a fluent response still contain unsafe or unsuitable advice?
- Does a local turn-score aggregate establish cloud conversation-level support?

## Evidence and cost

Source shapes verified 2026-12-15 against MIT Azure SDK samples at
`e5345c9da5382ac718401360bd48bda350e3e3c3`; exact attribution is in [NOTICE](../../../NOTICE.md).
The [evidence ledger](../../probes/evaluate-observe-improve.md) retains dated
Claude Haiku 5.5 and GPT-5.5 results, usage and cost uncertainty. The original
local run used malformed adherence inputs; later judge-only continuations did
not complete the corrected path. Preserve those receipts before any continuation. Raw notebook receipts
belong only under `.artifacts/nb54/`; sanitize any excerpt before sharing publicly.
The local target ceiling is USD 0.05. The separate USD 1 judge planning allowance
is not an enforced cloud billing limit: remote judging is not fully metered by this helper.
Five SDK invocations use two turn rows and one conversation: two coherence calls,
two FSI adherence calls and a two-turn coherence aggregate (six judge requests before
SDK retries). SDK token limits/retries remain SDK-controlled; this is not a billing cap.

The separate cloud helper remains source-only. The
[dated cloud probe](../../probes/2026-12-15-eval-targets.md) records storage HTTP 403
before target execution. Do not retry cloud jobs or change storage in this session.
Local TaskAdherenceEvaluator applies the FSI rubric as aggregate policy adherence;
it does not create the cloud custom rubric or return separate dimension scores.

Known issues: regional cloud evaluation support and GA/preview differences for rubric
safety and multi-turn evaluation; the compatibility matrix records current treatment.
Do not treat the shared GPT-5.5+ deployment choice as the platform minimum for every evaluator.

## Cleanup and accessibility

The local path writes only ignored receipts. The [inventory](../../delivery/cleanup.md)
also covers retained cloud probe resources; this path creates none.
Retain evidence and ask the named resource owner to handle cleanup outside notebook code.
Read the result counts aloud and offer the JSON text; no diagram or score relies on colour.
