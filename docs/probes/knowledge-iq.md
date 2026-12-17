# Knowledge and IQ validation evidence

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Evidence dates: **2026-12-15 UTC**; publication policy reconciled **2026-12-16 UTC**.
Notebook **41** has a verified live receipt. Notebooks **42-44: live run pending
(T24)**. Built artifacts and offline gates do not establish their live readiness;
T24's sequential live pass gates the workshop release. This report separates
actual service responses from the paths still awaiting a successful notebook run.
Raw tenant, subscription,
endpoint, principal, billing and request identifiers stay under ignored
`.artifacts/t16/` and `.artifacts/knowledge-iq/`.

## Environment and cost boundary

The runs use the configured reference Foundry project for Claude and newly created
workshop Search and Content Understanding resources. Search is Basic, one replica
and partition in West US; Content Understanding is AIServices S0 in West US.
Both disable local authentication and use resource-scoped Entra data roles.
**Retired configuration history:** the earlier CU setup created a dedicated
gpt-4.1-mini (2025-04-14, GlobalStandard capacity 10) deployment alongside
text-embedding-3-large (version 1, GlobalStandard capacity 1). The older chat
model is preserved here only to identify historical receipts; it must not be
used for current workshop execution. Current notebook 43 requires verified
analyzer support for a GPT 5.5-or-later model and a matching deployment/default
mapping. That prerequisite remains pending in T24.
The Claude `small` role resolves to **Claude Haiku 5.5**.

Search SDK **12.1.0**, Search REST **2026-10-01**, CU SDK **1.1.0**,
CU REST **2025-11-01**, and Anthropic SDK **2.18.0** are the validation baseline.
CU uses direct REST to retain the outer operation usage that the SDK poller omits.

The $0.25 per-notebook guard covers Claude tokens only. Search remains billable
while provisioned; CU pages and supporting GPT/embedding tokens are separate.
Service meter counts are retained in the raw receipts. No total Azure invoice or
all-service dollar ceiling is inferred from the Claude guard.

## Observed service and identity results

| Route | Actual result | Consequence |
| --- | --- | --- |
| Search Basic creation in East US 2 | HTTP 400 `InsufficientResourcesAvailable`: region out of resources required to provision new services | Same approved subscription, additive West US route used successfully |
| New Search/CU resources and data roles | Resource creation 201; both ready. Three deterministic scoped role assignments 201 | Existing resources and role assignments were not changed |
| Historical CU supported models and deployments, retired chat configuration | Prebuilt-document GET 200 listed gpt-4.1-mini and text-embedding-3-large; two dedicated deployments created 201 and ready | Historical evidence only. No Claude model was used as the extractor; current GPT 5.5-or-later support remains pending T24 |
| D05 ingestion and teller visibility | 21 current policies indexed; teller sees 13 through the pushed application filter | Superseded policies and answer keys excluded; this is not a delegated-user ACL claim |
| Initial minimal KB retrieve | HTTP 400 `InvalidRequestParameter`: `Value for MaxOutputDocuments must be between 50 and 200.` | Request limit changed from the sample's 3 to 50. All references are checked before selecting three extracts for Claude |
| Initial CU analyzer creation and defaults read | HTTP 400 `InvalidRequest` / `DefaultsNotSet`: `Defaults have not yet been set. Call 'PATCH /contentunderstanding/defaults' first.` | Configure initial mappings on the new CU resource before analyzer creation, even with per-call model mappings |
| Historical CU packet extraction after initialization | `Succeeded`; ApplicantName, RequestedAmount and AnnualRevenue each have confidence 1, but no source location or spans were returned | High confidence alone does not pass the grounding gate. The separate exact-value application check is labelled `source_origin: application-verified`, not CU-provided grounding. This is not a current notebook 43 pass |
| Disabled Entra test-user creation | HTTP 403 `Authorization_RequestDenied`: `Insufficient privileges to complete the operation.` | No user created. Notebook 42 uses synthetic GUID principals and explicitly labels the trusted-application filtering limitation |
| Web IQ ARM resource and new Entra app/service principal | Creation succeeded | Resource presence alone is not runtime readiness |
| Web IQ certificate credential | HTTP 400 `CredentialUntrustedIssuerAsPerAppPolicy` | No tenant-policy weakening; one-hour Entra client credential used for the availability probe instead |
| Web IQ app-only authorized-resource discovery | HTTP 200, empty array | Workload token is valid but has no accessible billing-account/application profile |
| Web IQ account settings | `No billing accounts are available for your account.` | No grant or profile-binding controls are available for the dedicated resource |
| Web IQ onboarding | Requires a ServiceTree service/GUID absent from this project's map | No unrelated service, evaluation profile, or commercial purchase used |

## Notebook execution ledger

The latest attempt, **J434 on 2026-12-15, 14:45:35 to 14:54:41 UTC**,
completed notebook 41 successfully in **545.62 seconds**. The seven executed
code cells exactly match the preserved spec, their execution counts are 1-7, and
there are no error outputs. The spec and four imported helper hashes matched
before execution, after execution and the independently inspected 2026-12-15
source snapshot. Later behavioral edits require source-identity reconciliation
and, if needed, a new T24 run; this receipt does not validate later changes.
The 2026-12-16 static comparison rechecked all ten preserved file hashes and
found all seven notebook 41 code cells unchanged. The policy, client and auth
helpers have identical parsed code; changes in the live adapter are confined
to the CU function and its two new model-selection guards. This is source
lineage evidence, not another live run. T24 validates the final release revision.
Claude Haiku 5.5 returned `end_turn` with **three native
`search_result_location` citation objects**, each resolving to the supplied
synthetic policy source and its text. The measured draft used **1,718 input and
899 output tokens**, with no cache tokens and a recorded configured-rate
estimate of **USD 0.000621** (USD 0.0006213 before six-decimal rounding at
USD 0.10/0.50 per million input/output tokens). This is a token-based estimate,
not an Azure invoice. The actual unsupported `temperature` probe returned
**HTTP 400**, and the unauthorized-reference negative check passed before
Claude. Search indexed 21 current policies, the teller visibility check found
13 authorized sources, and no GPT planner was called.

The independently inspected notebook receipt, raw response, source snapshots,
configured rates and job/result records are preserved with hashes under this
attempt's private `verified-41-evidence/` directory. This verifies notebook 41
only. Notebooks **42-44: live run pending (T24)**. The catalog may mark built
artifacts after the offline publication gates pass; it must not imply a clean
live notebook run for 42-44. Gate results and final acceptance are tracked
separately from this live-evidence ledger.

The earlier attempt, **J363 on 2026-12-15, 12:18:27 to 12:23:54 UTC**, completed
notebook 41's Search preparation, ACL visibility check, minimal retrieval and
Claude request. Claude Haiku 5.5 returned a completed answer with manual
`[1-1]` markers but no structured citation objects. The release gate correctly
rejected it; notebooks 42-44 were not started. The preserved response records
1,670 input and 927 output tokens, with a configured-rate estimate of
**USD 0.00063**. This is a failed notebook validation, not a citation success.
The prompt was then tightened to require native search-result citations and
reject manual reference labels as a substitute. J434 above is the successful
live rerun of that current prompt. The citation gate has not been relaxed.

An earlier attempt of notebook 41 on **2026-12-15, 07:04:46 to
07:19:59 UTC** passed setup, the 21-document preparation, the teller's exact
13-document visibility check, and minimal extractive retrieval. Its Claude cell
timed out after 480 seconds without a current response receipt. This is a failed
notebook run, not a successful end-to-end validation. The remaining batch was
cancelled before further model calls to diagnose the delay. A separate Entra
diagnostic had acquired a valid token in 104.21 seconds after 156.67 seconds of
imports; that result alone does not establish inference readiness.

A bounded follow-up on **2026-12-15** entered configuration imports at
08:07:12 UTC and the Claude client import at 08:08:26 UTC. Periodic stack traces
showed Python loading HTTPX and constructing Anthropic SDK response types. The
job ended during imports, before client construction, token acquisition, or an
inference request. It therefore establishes local SDK startup latency, not an
Azure inference failure. An explicit no-request SDK initialization cell now precedes the model-call
cell in all four specs. J434 subsequently executed that initialization and
completed notebook 41; the earlier import diagnostic alone did not establish
inference readiness.

A fresh attempt on **2026-12-15, 08:55:41 to 09:09:43 UTC** passed setup
but timed out after 600 seconds in Search data preparation. It never reached
the new SDK initialization cell or a Claude request. Before/after hashes for
the spec and four imported helpers match, and the executed artifact is retained
privately. Host free memory measured about 0.25 GiB during the attempt. This
result does not validate the SDK mitigation or establish a service failure.

| Notebook | Current evidence | Publication boundary |
| --- | --- | --- |
| 41 | Latest J434 passed at 14:54:41 UTC: seven code cells, 3 native citations, Claude input 1,718/output 899, estimate USD 0.0006213, actual temperature HTTP 400, and unauthorized-reference rejection. Historical J363 failed at 12:23:54 UTC with manual markers and no structured citations (1,670/927 tokens, USD 0.00063). Historical J250 direct code-cell run passed at 05:39:12 UTC with 3 citations (1,640/663 tokens, USD 0.000495) | Independently source/receipt-verified notebook-runner pass for the preserved 41 snapshot only; T24 reconciles any later behavioral changes |
| 42 | J250 complete ACL sets matched: teller 13, credit officer 7. The draft had 10 citations and input 2,873/output 1,600, estimate USD 0.001087, but was truncated mid-sentence | **Live run pending (T24).** Not a valid completed answer. Current run must verify stop reason and a complete bounded draft; native token enforcement and two-user authentication remain untested by the fallback |
| 43 | Historical CU extraction succeeded with the three fields and confidence 1, without source locations. Original-application exact-value grounding was added with an explicit provenance label. J254 stopped at model-rate configuration validation before external calls | **Live run pending (T24).** Current GPT 5.5-or-later analyzer support/mapping unverified; no completed confidence-gated Claude review or clean notebook-runner pass claimed |
| 44 | J250 direct source-code-cell execution passed at 05:38:24 UTC in **local provenance exercise** mode: Claude input 890/output 1,237; configured-rate estimate USD 0.000708. Exact-host and empty-allowlist tests passed; temperature returned actual HTTP 400 | **Live run pending (T24). Web IQ retrieval: not demonstrated.** The D05 fixture is local, never a service recording; direct code-cell success is not a clean notebook-runner pass |

J250's successful 41/44 entries are corroborated by their individual
local receipts; they do not imply the whole job passed. J434 now supplies a
clean notebook-runner pass for its preserved 41 snapshot. **Current clean
notebook runs for 42-44 remain pending in T24**, independently of the catalog's
built artifact state.

**Retired configuration history:** the actual CU usage object records `documentPagesMinimal: 3`,
`contextualizationTokens: 3000`, `gpt-4.1-mini-input: 3799`,
`gpt-4.1-mini-cached-input: 3584` and `gpt-4.1-mini-output: 52`.
These are reported service meters, not an inferred invoice. The application
grounding helper compares the extracted scalar values exactly with the original
D04 application JSON, without fuzzy matching, coercion or an answer key.
Matching values may receive `source_origin: application-verified`; missing or
mismatched values remain held. This establishes consistency with that input,
not CU service-side grounding or the input's truthfulness.

The notebook runner saves executed notebooks under `.artifacts/executed/`.
Each notebook writes its own receipt under `.artifacts/knowledge-iq/`; the CU
receipt includes raw operation usage, and Claude receipts include input/output
tokens and the estimate from the configured model rates.

The dedicated one-hour Web IQ Entra application credential expires at
**2026-12-15T06:08:11Z**. Earlier manual revocation of that exact credential is
optional; its identity and key ID stay in private receipts. Expiry does not
remove the application, service principal or billing resource; see
[cleanup ownership](../delivery/cleanup.md).

## Verification and source attribution

Unexecuted source previews for notebooks 41-44 were rendered and captured on
2026-12-15 in desktop and mobile layouts (eight variants, 40 inspected images).
Desktop prose and diagram labels are readable. Mobile prose and code examples
wrap cleanly, but the diagram labels are too small at their displayed size;
the adjacent prose equivalents remain readable. The preview also shows answer
text below closed-looking disclosure rows. Canonical-site mobile and disclosure
checks remain pending. These source previews establish neither live execution
nor complete code-cell, keyboard or screen-reader validation.

The earlier focused check, **J376 on 2026-12-15**, exited 0 with **117 tests passed
in 10.37 seconds** and scoped Ruff reporting `All checks passed!`. The command
was `.artifacts/t16/focused_native.ps1`; its test scope was
`test_knowledge_iq.py`, `test_knowledge_iq_live.py`, `test_auth_cli_timeout.py`
and `test_notebook_startup_timeout.py`. This includes the manual-marker regression,
which rejects an answer without structured citations and retains its response
receipt. The reviewer independently ran the first two files and reported
**99 passed**; that is a smaller test scope, not a conflicting count.

Earlier J218 passed 74 helper and adapter tests, including missing identity,
invalid principals, source/index mismatches, absent confidence, missing grounding,
answer-key/path escape, and deceptive domain names. All four specs compiled and
passed code-cell lint in the historical J214 check. Final repository gates
remain prerequisites for built-artifact acceptance. Remaining live receipts
belong to T24 and remain prerequisites for workshop release.

On 2026-12-15, the focused pure-helper suite printed **42 passed** in 72.77
seconds, including distinct publication/effective-date preservation. Its wrapper
printed its completion marker but the job watchdog then classified the whole
job as timed out; this is not an all-gates pass. A separate direct check exited
successfully and confirmed that an effective date is retained without inventing
a publication date. Private evidence-verifier and timing scripts compiled
successfully. J434 now verifies the current notebook 41 execution. Full
repository gate receipts accompany the scoped publication review; current clean
notebook executions for 42-44 remain pending in T24.

Primary contracts are registered in [references](../references.md); adapted MIT
sample paths and complete commit SHAs are in [NOTICE](../../NOTICE.md). Service
errors above take precedence over inferred behavior from those samples.
