# T21: operate and cost labs

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Scope: notebooks 60 and 61 in modules 48 and 49; helpers, focused unit tests, facilitator run sheets, compatibility evidence and cleanup inventory. Follow the approved upgrade plan and research sections 4.3, 5.9 and 10.

## Acceptance and evidence

| Requirement | Deliverable | Current evidence |
|---|---|---|
| Messages model=auto and hosting eligibility | Notebook 60 and operate_cost helper | J435 offline positive-path and complete-pool checks pass; J438 rejects Auto before network. Recorded T9 live 400 is explicitly reused; no successful route claimed |
| Cost per case and coverage gap | D08 recomputation, measured usage and GPT comparison | J438 direct Haiku answer: 152 input / 125 output tokens, USD 0.0000777 configured estimate. Source citations distinguish synthetic GPT coverage from live enforcement and billing |
| Quotas, throttling and fallback | Notebook 61 and resilience helper | J435 focused tests pass; J438 records primary OTPM bottleneck, injected 429 trace and real approved Haiku fallback (122 / 128 tokens, USD 0.0000762). No load test |
| Data boundary | Explicit approved deployment policy | J438 rejects fictional US-zone to Global fallback before network; same-zone rehearsal is labelled, not a deployed Data Zone test |
| Lab contract | Specs, README, concept doc and two run sheets | All 20 CONTRIBUTING teaching components inspected; J438 validates both expected temperature HTTP 400 probes and nonempty answers. J367 diagram inspection passes; final rendered site inspection remains |
| Publish | Built catalog modules and generated notebooks | J438 retains earlier-source live evidence. Current notebooks 60 and 61 are live run pending (T24) after the coverage-grouping and stop-reason changes. Per the coordinator's 2026-12-15 acceptance update, publish after all offline/site gates pass with that boundary visible; release still requires T24 |
| Attribution and cleanup | NOTICE and inventory rows | Exact MIT source paths and SHAs in source audit; F141 learner receipt path aligned. No Azure resources created; raw receipts and executed notebooks archived with hashes |

The bounded router attempt completed its quota preflight in J523 at 21:41 UTC
on 2026-12-15: four HTTP 200 regional usage responses each reported 3000/3000
normal router quota units used. No provisioning, attestation or inference took
place; model availability was not reached. Earlier credential-launch failures
and the successful mapped-cache continuation remain distinct private receipts.

Use one shared USD 0.10 model budget per notebook with at most four attempted calls, no SDK retries, bounded output and prompts. Actual deployment prices must be configured; estimates do not equal invoices. The lead's 17:20 and 19:25 UTC directions supersede the earlier no-attestation instruction for one separate, bounded router probe: use an isolated tagged account, an eligible Claude 5.5 pool, at most three 32-token requests, and remove every resource created by that probe. Preserve shared deployments. Stop on quota or policy failure and retain its exact evidence; the learner fallback remains. Keep raw evidence under gitignored .artifacts/t21/ and .artifacts/executed/.

## Work split

Root: notebook specs, model-cost helper, documentation, cloud verification, integration and final gates. T51: read-only source audit. T52: isolated helper and focused tests. Other task files are out of scope. Batch review findings and leave modules designed until offline and site gates support publication. Keep notebook 61's current live run pending (T24) label through publication; T24 remains a release requirement.

## Resume checkpoint

J328 built and linted both candidates, then stopped at 53 passed / 1 failed focused tests; the notebook runner never started. The assertion was corrected to distinguish cent-rounded D08 ledger costs from precise recomputation; scoped Ruff import formatting was also fixed.

The first review identified an SDK boundary error (F118): unsupported `temperature` is absent from the locked SDK's Python signature. The helper now sends that allowlisted negative parameter through `extra_body`. A real `AnthropicFoundry` client with a mock HTTP transport checks the HTTP 400 path, one attempted transmission and retained budget reservation. This is an offline regression, not service evidence. F119 now plans the primary Sonnet workload against its own quota; F120 adds the dedicated current quotas reference. Delegated T60 inspected all 20 teaching components and the source/cleanup records.

J364 passed all 56 focused tests, scoped Ruff and both candidate notebook code/style checks. J367 rendered the original SVG at 1,000 and 760 pixels; both actual images were inspected with readable labels and no overlap or clipping.

J374 failed during mapped CLI token acquisition, before notebook execution. J379 acquired a mapped cached Foundry token but was cancelled after recursive notebook discovery stalled before any notebook start was observed. Neither returned model usage. J383 used the same repository `run_one` gate with the two exact notebook paths and completed both cell sequences. Receipt inspection found an empty visible answer at the 128-token cap, so this is not full lab acceptance. The helper now explicitly disables thinking for these short explanations and both specs assert nonempty text. J387 verifies the corrected SDK body and candidate lint offline; its result must be checked. A new live pass remains required. Preserve J383 receipts under `.artifacts/t21/j383/`; never relabel them as evidence of the later fix.

J435 passed 56 focused tests in 10.64 seconds, scoped Ruff and both candidate lints. F141 now uses a learner-facing receipt path, `.artifacts/60-cost-per-case/receipt.json`, in the spec, README, concept guide, run sheet and cleanup inventory.

J438 passed the corrected real notebook runs at 14:51 UTC. Inspected outputs contain coherent visible answers: notebook 60 used 152 input / 125 output tokens, notebook 61 used 122 / 128, both on Claude Haiku 5.5. Total configured-price estimate USD 0.0001539; two additional expected temperature HTTP 400 probes returned no usage. Both guards retained two attempts and USD 0.0009472 reserved. No Auto request or cloud resource creation occurred. The live source hashes were unchanged; later date/evidence edits are publication-only.

The validation slot was released immediately. T69 handles Q40's two-file shared SVG site fix with a self-contained fixture and clean-tree tests. T21's publication candidate must build modules 48/49 and pass final gates before the shared catalog changes from designed. Preserve other tasks' dirty paths and stage only T21 hunks. The private candidate script extracts only T21's shared catalog, compatibility, attribution and cleanup sections into an archived review tree. Its preparation is not a validation result. Full repository gates and final independent review remain required.

J454 built that candidate on `12bb65a7` and confirmed both notebooks' executed code cells match. It passed 940 unit/contract tests with 7 skips; the two failures were the T21 practical-section heading and the existing notebook 47 NOTICE citation. Full Ruff and every generated-content/link/no-delete gate passed (38 notebooks). The heading is corrected; J458 passed its exact contract in 5.72 seconds and the concept freshness check. Q50 assigns the citation fix to its owner. Q51's separate shared parser-only fix is committed as `12bb65a7`, with 24 focused tests and Ruff passing in J452. T69's site check and the remaining publication gates still prevent a final completion claim.

F143 identified that notebook 61 did not retain its stop reason at the 128-token
cap. J438 therefore cannot establish an untruncated answer for that notebook.
The current source prints and saves the stop reason with an explicit complete,
truncated or other-stop status, and requests two sentences within 50 words.
J469 rebuilt both notebook candidates and passed code/style lint. J474 stopped
at credential acquisition before notebook execution, so it adds no model result.
The coordinator's 2026-12-15 decision moves the fresh notebook 61 run to T24;
release remains blocked on that validation. Notebook 60's unchanged live code
retains its immutable J438 evidence. The citation fix is available in owner
commit `7352dc1`. A new publication candidate must include the committed T69 SVG
fix and pass all gates; none of these preparations is a final publication claim.

The O5 model audit confirms that T21 generation defaults, allowlists and
notebook examples use Claude 5.5. The source audit no longer lists older models
as guidance; the sole older model ID in focused tests is explicitly labelled
as a negative fixture that must be rejected.

J475 verified all 551 source files in the then-current site candidate, then
timed out during dependency installation. Its customer build and Node tests
did not run. Preserve that failure evidence. The subsequent T20 baseline
change invalidated that candidate for promotion. J478 timed out during the
fresh archive extraction, so its partial candidate is unusable. J479 retries
preparation with a longer bounded job; no dependency, build or test result is
claimed for either preparation attempt.
