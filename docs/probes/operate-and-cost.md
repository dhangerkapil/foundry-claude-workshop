# T21 operate and cost evidence

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

The current sources of both notebooks are **live run pending (T24)**: notebook 60
now groups D08 coverage by model ID rather than deployment alias; notebook 61
records stop reason and answer status. Historical receipts below remain unchanged.

## Offline publication validation, 2026-12-15

J528 validated an isolated candidate with catalog modules 48 and 49 set to
`built`: all nine repository gates passed, including **1,336 Python tests with
3 skips**, notebook regeneration checks and lint. The customer site built
**186 pages**, all **32 Node tests** passed, and the export integrity check
matched all **625 source files**. These are offline publication results, not
new live inference evidence. The catalog records published availability;
current-source live validation remains assigned to T24. The older gate
checkpoints below retain their failures and are superseded by this evidence.

## Bounded router preflight, 2026-12-15 21:41 UTC

The authorized isolated-account attempt stopped at its read-only quota gate.
All four regional usage endpoints returned HTTP 200 for
`OpenAI.GlobalStandard.ModelRouter`:

| Regional endpoint | Current value | Limit | Available |
|---|---:|---:|---:|
| East US 2 | 3000 | 3000 | 0 |
| West US 3 | 3000 | 3000 | 0 |
| Sweden Central | 3000 | 3000 | 0 |
| Central US | 3000 | 3000 | 0 |

These are the API's quota units, labelled "Tokens Per Minute (thousands)";
do not call them 3000 TPM or sum them into independent regional capacity.
The existing shared router was not modified. No account, deployment, provider
attestation or model request was created. Model availability was not queried
after the quota gate failed; this is not evidence that the model is absent.
There is no selected model, token usage or cost-per-case measurement from this
attempt. The learner's direct-call path and explicitly labelled router fallback
remain unchanged.

J518 stopped before the runner because the detached job lacked identity variables.
J520 then timed out acquiring an ARM token through Azure CLI, before any ARM call.
J523 continued the same bounded attempt using the mapped, unexpired token cache;
tokens remained in memory. Its four quota reads completed at 21:41:15 UTC.
The private receipt retains the original start time, predecessor hash, exact
responses and `cleanup: not_needed`; no resource deletion was necessary.

## Historical notebook evidence

Both notebooks passed their then-current cell assertions on 2026-12-15 at 14:51 UTC (J438), including visible answers and both expected temperature HTTP 400 probes. Notebook 61's stop reason was not retained in that run. Its F143 correction now records stop reason and answer status, with **live run pending (T24)**; J469 rebuilt both candidates and passed code/style lint. J474 stopped at credential acquisition before notebook execution and made no model request. Repository and site publication checks were pending at that earlier checkpoint; the offline publication validation above supersedes that status. No successful Messages Auto route is claimed.

| Requirement | Implementation | Evidence / limit |
|---|---|---|
| Messages Auto | Bounded helper with complete trusted-pool prerequisite | Positive branch tested with a stub; no new Auto transmission until pool is verified. Earlier [T9 live probe](2026-12-15-api-versions-router.md) returned400; not a successful route |
| Cost per case | Notebook60 recomputes synthetic D08 and records direct Claude usage | Denominator and finite-price tests; no invoice or GPT enforcement claim |
| Resilience | Notebook61 and resilience_lab | 42 focused resilience tests; injected 429 and fictional zone metadata labelled; one real approved Haiku fallback completed in J438 |
| Safety | Shared USD0.10, max4attempt guard, SDK retries0,128output cap | Reservations retained after errors; unknown prices and incomplete pool rejected before send |
| Provenance | [Source audit](operate-cost-source-audit.md), NOTICE | Learn fetched2026-12-15; MIT pattern paths and full SHAs recorded |

Raw execution receipts remain in gitignored local artifact folders named in the cleanup inventory. No cloud resources, deployments, gateway policies or budgets are created.

## Historical live and focused offline evidence

J435 passed all 56 focused tests in 10.64 seconds, scoped Ruff, and code-cell/style lint for both rebuilt notebooks. The notebook 60 learner receipt now uses `.artifacts/60-cost-per-case/receipt.json`; historical review evidence keeps its original private path.

J438 then executed both exact notebooks with the repository's unchanged `run_one` gate. Notebook 60 completed at 14:51:41 UTC in 10.55 seconds; notebook 61 completed at 14:51:53 UTC in 11.78 seconds. Actual retained outputs were inspected: both contain visible explanations. Notebook 60 ended with `stop_reason=end_turn`. Notebook 61 used all 128 output tokens but did not retain its stop reason, so this evidence cannot establish that its answer was untruncated (review finding F143). Neither depends on a successful Auto route or an actual service throttle.

| Notebook | Observed model | Input / output tokens | Configured-price estimate | Reserved for two attempts |
|---|---|---|---|---|
| 60 | Claude Haiku 5.5, Hosted on Azure version 2 | 152 / 125 | USD 0.0000777 | USD 0.0009472 |
| 61 | Claude Haiku 5.5, Hosted on Azure version 2 | 122 / 128 | USD 0.0000762 | USD 0.0009472 |

The successful calls total **USD 0.0001539** using configured USD 0.10 / 0.50 per million input / output tokens, with no cache tokens. This is a token-price estimate, not an invoice. Both real unsupported-temperature probes returned HTTP 400 without usage; absent usage is not proof of zero billing. Four transmissions occurred in total, with SDK retries disabled. Each notebook retained the failed attempt's reservation.

Notebook 61 separately calculated 76,000 ITPM and 8,540 OTPM for the primary Sonnet workload. The configured 8,000 OTPM is the binding constraint. Its 429 and Data Zone exercises are explicitly local injections, and its actual fallback was the configured Global Standard small role. Auto was rejected before network in notebook 60. No deployments, provider attestations, gateways or cloud budgets were created.

The private launch receipt records unchanged source hashes throughout execution, one credential fetch from the existing mapped cache, and no credentials written to disk. The executed notebooks retain the actual model text. Later publication-only changes to verification dates do not change the executed code cells. J383's earlier blank answers remain archived and are not reused as proof of the correction.

## Historical publication gate checkpoint (superseded)

J454 tested an isolated built-catalog candidate from commit `12bb65a7`. Both publication notebooks' code cells matched their J438 executed versions exactly. The full unit/contract run recorded **940 passed, 2 failed, 7 skipped** in 234.86 seconds. Full Ruff, matrix/concept/README freshness, all 38 notebook build and lint checks, 599 relative links across 158 Markdown files, and the no-delete scan of 162 Python sources/specs passed.

One failure was this lab's exact practical-section heading: `Data classification and responsible use` did not satisfy the required `Data classification` heading. The heading is corrected without changing its guidance; J458 passed that contract (1 test, 5.72 seconds) and confirmed all 15 concept tables are current. The other failure is the pre-existing notebook 47 upstream citation in NOTICE, which the documentation contract mistakes for a local script. Its owner is handling that citation under Q50; no test exemption is added. These results are not an all-green publication claim. At J454, shared catalog modules 48/49 remained designed pending the remaining gates, site integration, scoped commit and review. The later offline publication validation above supersedes that checkpoint.

The shared gateway-test Ruff failure was separately fixed in `12bb65a7` under lead authorization Q51. J452 passed all 24 gateway tests and scoped Ruff. That commit changes only the parser import and two calls to the already-locked `defusedxml` parser, preserving the tests' assertions. It does not change gateway behavior.

## Earlier checkpoint, superseded by the results above

- J328 built both candidate notebooks using the repository builder API and passed code-cell and style lint for both.
- Focused tests: 53 passed, 1 failed. The failure compared full-precision cost per case with D08 values calculated after rounding model totals to cents. For AGT-016, USD2.69676 over22 cases differs from USD2.70 over22 cases. The revised test now asserts each calculation explicitly; its rerun is pending.
- Scoped Ruff found one import-format issue in the cost test; fixed, rerun pending. Resilience helper previously passed42focused tests and Ruff.
- The J328 notebook runner did not start because the test command failed. No live inference, Azure mutation or deployment creation occurred during that job. At that checkpoint, last-verified headers were pending and modules 48/49 remained designed.
- Required remaining evidence: focused tests and Ruff, both real notebook executions, dated usage/cost receipts, catalog publication, generated navigation, all repository gates and independent final review.

## Review-fix validation, 2026-12-15

J364 completed at 12:20 UTC. All **56 focused tests passed** in 9.83 seconds;
scoped Ruff, code-cell lint and style lint passed for both candidate notebooks.
The real locked `AnthropicFoundry` SDK with a mock HTTP transport confirms that
the allowlisted negative parameter reaches the JSON body through `extra_body`,
returns a simulated HTTP 400, retains its reservation, and cannot bypass the
attempt cap. No network or actual credential is used in this regression test.

Notebook 61 now plans against the primary Sonnet role's limits and labels that
role in its output and receipt. Its references include the current dedicated
Claude quotas page. A self-contained SVG with alt text and a prose equivalent
replaces Mermaid fences so the architecture displays in notebook viewers.
J367 rendered the SVG at 1,000 and 760 pixels. Both actual PNGs were inspected:
labels remain readable, with no overlap or clipping. Source and render hashes
are retained in the private render receipt. This verifies the diagram itself;
the complete generated site page has not yet been inspected.

At J364, full live notebook executions, measured cost, publication, repository-wide
gates and independent final review were outstanding. This offline validation made
no Azure calls or resource changes.

## Live execution attempts, 2026-12-15

- J374 stopped before the notebook runner: the mapped CLI returned a nonzero
  exit code during credential acquisition. No notebook result or model usage
  was returned. Its private failure receipt retains source hashes and UTC times.
- J379 acquired an existing mapped cached Foundry token, kept only in memory.
  Whole-repository notebook discovery then stalled before any notebook start
  was observed. The job was cancelled through AgentBus; no successful inference
  or measured cost is claimed.
- J383 executed both exact notebook files using the repository's unchanged
  `run_one` function. Both cell gates exited successfully at 12:56 UTC, in
  17.47 and 13.62 seconds. Receipt inspection then found an acceptance gap:
  both notebooks printed no visible answer text; notebook 60's retained
  response also records `stop_reason=max_tokens`.
  Successful cell execution alone therefore does not verify the complete lab.

| Notebook | Observed model | Input / output tokens | Configured-price estimate | Reserved for two attempts |
|---|---|---|---|---|
| 60 | Claude Haiku 5.5, Hosted on Azure version 2 | 154 / 128 | USD 0.0000794 | USD 0.0009472 |
| 61 | Claude Haiku 5.5, Hosted on Azure version 2 | 124 / 128 | USD 0.0000764 | USD 0.0009472 |

Prices were configured at USD 0.10 / 0.50 per million input / output tokens;
these are estimates, not an invoice. Both actual temperature probes returned
HTTP 400 without usage; their absent usage is not proof of zero billing. The
429s remained injected, and no Auto request was sent. Notebook 61's primary
Sonnet quota plan identified output TPM as the bottleneck: 8,540 required
against a configured 8,000, independently of spare request/input capacity.

The corrected helper explicitly disables thinking for these short visible-text
explanations, and both notebooks now reject an empty answer. J438 above provides
the fresh live validation of that correction. J383's original
receipts and executed notebooks are archived under `.artifacts/t21/j383/` so a
later attempt cannot overwrite this evidence.

J387 then passed all 56 focused tests in 14.71 seconds, scoped Ruff, and both
candidate notebook code/style checks with the corrected explicit thinking
parameter and nonempty-answer assertions. This verifies the SDK request
contract offline; J438 subsequently validated the visible-answer path live.

No deployment, provider attestation, gateway policy or cloud budget was created.
These earlier host and credential attempts do not establish successful routing
or zero billing. Raw review receipts remain private under `.artifacts/t21/`.
