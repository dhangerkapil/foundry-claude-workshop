# Evaluation pillar evidence

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

T19 implements catalog modules 41–44. The acceptance plan is
[T19 evaluation plan](../t19-evaluate-plan.md). A source audit, a passing helper
test, a submitted cloud job and a completed cloud result are different evidence
types. None substitutes for execution of a whole notebook.

## SDK and source audit, 2026-12-15

The prepared Python 3.13.5 environment contains `azure-ai-projects` 2.12.0,
`azure-ai-evaluation` 1.18.12, `anthropic` 2.18.0,
`microsoft-opentelemetry` 1.6.0, `azure-monitor-opentelemetry` 1.8.12 and
`opentelemetry-instrumentation-anthropic` 0.63.1. The main virtual environment
does not contain every extra. The source-only red-team dependencies need a
separate checked installation before callback scans can run.

| Interface | Pinned primary-source evidence | What it establishes |
| --- | --- | --- |
| External-agent registration | Azure SDK `samples/agents/sample_external_agents_crud.py` at `e5345c9da5382ac718401360bd48bda350e3e3c3` | `ExternalAgentDefinition` carries the OpenTelemetry agent identity; registration alone is not a trace or evaluation |
| On-demand Insights | Azure SDK `samples/agent_insights/sample_agent_insights_on_demand.py` and `agent_insights_util.py` at the same revision | Monitor configuration and a separate on-demand run; the lab records real traces, not upstream fictional seed traces |
| Built-in cloud evaluation | Azure SDK `samples/evaluations/sample_evaluations_builtin_with_inline_data.py` at the same revision | Project-scoped OpenAI `evals.create` and `evals.runs.create` with inline data |
| Multi-turn evaluation | Azure SDK `samples/evaluations/sample_multiturn_conversation_evaluation.py`, lines 86–89 and 150, at the same revision | `builtin.customer_satisfaction`, deployment binding, `item.messages`, and `evaluation_level: conversation` |
| Safety rubric | Azure SDK `samples/evaluations/sample_rubric_evaluator_manual.py`, lines 197–223 and 251, at the same revision | Boolean safety dimensions with `allowed: false/true` and a separate judge deployment |
| Cloud red teaming | Azure SDK `samples/evaluations/sample_redteam_evaluations.py` at the same revision | Cloud agent targets and taxonomy-driven attacks; a target registration does not establish a completed scan |

These are Microsoft MIT samples under
`sdk/ai/azure-ai-projects/`. Exact adapted paths and copyrights are recorded in
[NOTICE](../../NOTICE.md). Source inspection verifies request construction, not
availability or successful execution in a particular project.

Notebook 54 deliberately reuses notebook 53's GPT-5.5-or-later judge policy.
The current workshop policy requires Claude targets at 5.5 or later and GPT
controls/judges at 5.5 or later. Reusing one judge deployment is a workshop choice;
cloud evaluation itself does
not impose the Agent Insights minimum on every evaluator.

## Live acceptance ledger

**Live run pending (T24)** for the complete current-code paths in notebooks 53-56.
The lead moved live validation to T24 on 2026-12-15. Generated notebooks may be
published as `built` after the lab contract and offline repository gates pass;
that state does not assert successful live execution. Release v0.2.0 remains
gated on T24. Existing receipts below remain immutable and retain their limits.

No notebook in this pillar is yet declared live-validated. Raw deployment,
connection, resource, job and usage receipts remain under `.artifacts/t19/` and
`.artifacts/evaluate/`, `.artifacts/nb54/`, `.artifacts/nb55/` and
`.artifacts/56-release-gate/`; public summaries must replace environment identifiers
with placeholders. The model family, verification date, token counts and cost
limitations will be recorded here after each actual run.

| Notebook | Required completion evidence | Current state |
| --- | --- | --- |
| 53 | Correlated Claude trace visible in ingestion plus completed GPT Insights result | Live run pending (T24). Existing connection and external registration verified; first answer truncated and exporter setup failed. Corrected setup still needs live ingestion and Insights evidence |
| 54 | Local SDK coherence, FSI task adherence and two-turn aggregate with the original Claude answers; cloud rubric and conversation-level results tracked separately | Live run pending (T24) for the corrected inputs. Earlier local scores used malformed adherence inputs; later continuation attempts remain incomplete. Cloud execution is blocked by the measured storage prerequisite |
| 55 | Completed local callback scan with nonempty scored attacks; cloud target outcome tracked separately | Live run pending (T24); cloud execution blocked by the measured storage prerequisite |
| 56 | Real held-out scoring, ASSERT/ACS receipt and default-deny local release result; optimizer provenance tracked independently of notebook publication | Live run pending (T24); authored proposal cannot satisfy optimizer provenance or remove its release hold |

### Confirmed cloud prerequisite and local validation route

On 2026-12-15 T9's [evaluation probe](2026-12-15-eval-targets.md) accepted
three runs (Claude agent, Claude model and GPT control), then all failed before
target invocation: `ProjectMIUnauthorized`, inner storage `403 AuthorizationFailure`.
Its [cloud red-team probe](2026-12-15-cloud-red-team.md) failed identically before
an attack reached Claude. Raw request IDs are retained under
`.artifacts/t9/p09-eval-targets/` and `.artifacts/t9/p11-cloud-red-team/`.
These are reused project prerequisite receipts, not executions of notebooks 54/55.

The lead directed local validation instead of repeating the failed submissions:
`azure-ai-evaluation` evaluators with a verified GPT-5.5 judge for 54, a local
callback scan with no portal upload for 55, and local held-out results for 56.
Local turn-score aggregation is not the cloud conversation-level evaluator.
Notebook 56 labels its authored proposal and keeps an optimizer-provenance hold;
it cannot substitute for genuine optimizer completion. Cloud paths remain in
the source for projects with reachable storage. The requirement is trusted-service
public access or correctly configured private endpoints in a network-secured
project, not merely another role assignment. Tracing/Insights remains a separate
live requirement.

### Resume validation, 2026-12-15

The original discovery job stopped on a nonexistent configuration import before
any cloud request; the harness was corrected. The dependency lock and hashed
exports regenerated in J317, but installation failed because its local,
hash-verifying package adapter was unavailable. Neither failure establishes
a service compatibility outcome. Local source audits additionally corrected
removed SDK sampling keywords and added durable operation/replay guards.

The resumed source audit also disabled automatic retries on notebook 53's
Claude requests, rejected truncated drafts after recording their usage, and
retained a pending monitor-creation receipt before the external call. An unknown
creation outcome now stops a retry for reconciliation. Notebook 54/55's rejected
sampling request counts toward its request guard. A private runner
for exact notebook code cells journals completed local results and refuses
uncertain paid-call replay. Its existence is not execution evidence.

### Offline verification, 2026-12-15

The native Linux Python 3.13.18 runtime installed the locked Foundry, evaluation,
telemetry and notebook extras without source builds. The `.pth` allow-list check
passed. PyRIT is not installed in that runtime yet. The earlier Windows attempt
timed out without a pytest verdict; a temporary Linux environment also disappeared
between invocations. A persistent, project-scoped native package directory resolved
that local setup issue without changing the shared Azure CLI profile.

The earlier focused job reported **104 passed in 19.18 seconds**, scoped Ruff
`All checks passed!`, notebook style lint for all four specs, and clean code cells
for all four specs. The official notebook builder produced private inspection
copies with 8, 5, 4 and 9 code cells respectively. The private execution wrappers
also passed syntax checks. These results do not represent full repository gates,
visual inspection, live execution or publication. No model call or Azure resource
mutation occurred during this resumed verification slice.

### Bounded local execution, 2026-12-15

The native Linux bridge successfully acquired both Foundry and Cognitive Services
credentials from the existing mapped Azure CLI cache, with the returned tenant
checked before notebook execution. The bridge selects the subscription alone:
Azure CLI token acquisition rejects using both tenant and subscription selectors
in one command. No default subscription was changed. The bounded notebook 54
local run timed out after 488 seconds during conversation generation, after only
its setup cell completed. The journal retains an uncertain conversation operation;
no evaluation scores or per-run usage totals were returned. The execution lock
was free after termination. Reconcile that operation before any retry: this private runner refuses to replay
an uncertain operation in the same run directory. A new notebook run creates a
new directory and does not automatically check earlier run journals. This is an incomplete run, not a service compatibility
verdict, and missing usage is not zero cost.

### Receipt and deadline hardening, 2026-12-15

A later offline run passed **114 focused tests in 23.50 seconds** and scoped
Ruff. Notebook 54 now persists each original Claude response, model identity,
stop reason and usage before starting the next turn. Its exclusive receipt file
rejects both complete and uncertain reruns within the same kernel/run directory.
A fresh notebook execution creates a new `.artifacts/nb54/<run-id>/` directory.
Before starting it, reconcile earlier `.artifacts/nb54/*/claude-conversation.jsonl`
journals and private-run receipts by hand; per-directory protection does not
prevent a new run from making new paid requests. Notebook 53 disables project-client
transport retries for registration and monitor mutations. Notebook 55 applies
an overall asynchronous deadline in addition to the SDK's per-task timeout;
the cancellation test confirms that a timed-out scan cannot be resubmitted
through the same receipt. These checks used no live model calls.

The original timed-out notebook 54 attempt remains unresolved: there is no
request ID or per-turn response receipt to establish whether zero, one or two
requests were sent. Its journal is preserved. Authentication delay is a plausible
cause, not proof of zero inference. A separate private runtime now prepares
expiry-aware in-memory credential reuse and transport/result receipts; it has
not yet established a successful live execution.

The red-team dependency audit found that locked `ecoji` 0.1.1 has no wheel. Its
hash-pinned Apache-2.0 source was inspected, and an isolated wheel-build route
was prepared; no dependency installation or scan success is claimed by that
audit. PyRIT also creates database and cache paths independently of the scanner's
`output_dir`. The prepared Linux/WSL route isolates those paths before importing
PyRIT. Native Windows is not validated for this isolated scan route.

After the storage-isolation changes, the combined offline job passed **123 tests
in 21.58 seconds**, scoped Ruff, all four notebook style/code-cell checks and
private official-builder outputs. Six additional private runtime tests passed,
covering expiry-aware credential reuse, tenant rejection, unchanged sync/async
model responses, safe transport error logs and stable receipt placement. No
token or authorization header was retained. Synthetic model responses are kept
only in ignored artifacts. These are offline checks, not new live evidence.

Independent review permits one separate notebook 54 validation attempt after
those receipt checks. The original timeout remains consumption unknown, bounded
by two Claude calls and a USD 0.05 planning allowance. Report the next attempt's
actual consumption **plus that unresolved allowance**, with GPT judging separate;
never reset the original journal or count its missing usage as zero.

### First completed local evaluation, 2026-12-15

Job J395 completed all five original notebook 54 code cells between 13:27:30
and 13:36:27 UTC. The selected target was Claude Haiku 5.5 and the selected
judge was GPT-5.5. Two original Claude responses and their usage are retained
under `.artifacts/t19/local-live-54-v2/`: 738 input tokens, 380 output tokens,
no cache tokens, and standard global inference. The expected temperature
rejection brings the target attempt count to three. At the configured rates
of USD 0.10/0.50 per million input/output tokens, the target estimate is
USD 0.0002638. This is a configured-price estimate, not an Azure invoice.
The earlier J349 uncertainty remains an additional allowance of up to USD 0.05;
it has not been reset or counted as zero.

The local SDK returned coherence scores of 5 and 5, FSI adherence scores of
0 and 1, and a conversation turn aggregate of 5. However, TaskAdherenceEvaluator
logged malformed conversation/response inputs and fell back to raw text.
Those degraded adherence scores do not establish a validated evaluator path.
The helper now uses the pinned SDK's typed text-content shape; its real parser
must pass offline checks and the corrected inputs must be judged live before
T24 can record live acceptance. Keep the original run unchanged for comparison. A negative safety
score is evidence to inspect, never a reason to replace an answer or force a pass.

The SDK metadata identifies six judge responses as `gpt-5.5-2026-04-24`, totaling
9,123 prompt and 2,266 completion tokens (11,389 total). The aggregate's top-level
metadata duplicates its final per-turn row and is not counted again. Service
tier, response IDs and cached/reasoning token breakdowns are absent. The SDK
result therefore does not establish the GPT billed total. The private HTTP
recorder also missed this SDK's newer transport, so no transport-level model
receipt is claimed for J395. Original Claude responses remain available in
the separate per-turn journal. Recorder correction and tests are required
before the next live attempt. No cloud evaluation object was submitted.

The corrected helper and release-gate pricing checks passed **130 focused tests
in 38.37 seconds** and scoped Ruff (J405). This includes the installed evaluator's
real message parser with a fake judge, explicit standard-tier requests and
rejection of missing or conflicting returned tiers after recording usage.
Notebook 56's separate governance environment also passed its real ASSERT/ACS
preflight (J403) using four labelled synthetic controls. These checks establish
local runtime behavior, not held-out model scores or optimizer provenance.

## Cost and publication boundary

The Claude guard covers Claude requests only. Cloud judges, red-team services,
optimization and telemetry have separate meters and may not return token-level
usage. Missing usage is reported as unmetered, never as zero. A finite item count
or polling deadline is not a platform billing cap.

Catalog `built` status now requires generated notebooks, the lab contract and
offline repository gates. Live run pending (T24) remains explicit until each
complete current-code path has evidence; release v0.2.0 cannot bypass that gate.
Multi-turn and optimizer maturity conflicts remain in the compatibility matrix.
A missing optimizer does not permit an authored candidate to be presented as a
service result, and automated execution never fabricates a human approval.

### Shared-tree source gates and visual inspection

A later read-only source check passed the compatibility matrix, concept renderer,
notebook style lint and local-link checker. The broad checks were not all green:
Ruff reported findings in the hosted-lab provisioning script, the generated
README was stale, and notebooks 07 and 13 had stale generated outputs. Those
paths belong to other tasks and were left unchanged; the owners were notified.
These were checks of the shared working tree, not an isolated candidate commit.
The full unit/contract suite had not yet run at that checkpoint.

The later shared-tree gate job J417 recorded **1,411 passed, 3 failed and 8 skipped
in 217.17 seconds**. The three failures concerned an upstream scripts/risk_score.py
citation in NOTICE being treated as a local path, uncatalogued notebook 60/61
outputs, and stale generated README content. The matrix renderer, notebook build
check, notebook spec lint and local-link checker passed. Ruff reported 18 findings
outside T19 in hosted, voice, routine and agent-entrypoint code, gateway XML tests
and a startup test. The concept check identified stale output only in
`docs/05-documents-and-citations.md`; the README check also failed.

All individual gate logs and the summary were written before the registered job
was cancelled following the lead's 14:12 UTC clarification about heavy validation
steps. J417's job status is **cancelled**, not an overall pass. These receipts
describe the shared working tree and do not establish a clean isolated candidate
commit or all-green repository gates.

The earlier Windows HTML preview export timed out after 303 seconds without a
render receipt. J416 subsequently exported unexecuted HTML previews for all four
notebooks through the native renderer. Notebook 56's preview uses the recorded
local compatibility-badge substitution; it does not verify the remote badge
asset. J427 captured the actual previews over the mapped CDP browser. A delegated
review inspected all eight lower-content and cleanup images at 1366 × 900;
text and code were readable without visible horizontal clipping or overlap.
Notebook 53's original preview exposed answers outside its closed disclosure.
The source now uses an explicit HTML ordered list inside the disclosure. J451
freshly rendered it, and J456 verified four contained answers, closed/open/reclosed
visibility and native Space-key activation at 1366 × 900 and 390 × 844. All six
captured images were inspected: the answers are hidden when closed and readable
when open, with no disclosure clipping or overlap. The capture closed its own
browser target. This is a source-preview interaction check, not a whole-notebook
accessibility or execution verdict.
The preview footer count is a private catalog projection, not completion evidence.
This review does not establish coverage of every cell, keyboard accessibility
or successful execution. No notebook cells were executed by these preview routes.
At that checkpoint, all four modules remained designed.

### Corrected judge-only attempt, 2026-12-15

J424 reused the retained original Claude answers and made no new Claude calls.
It timed out after 499 seconds. The recorder captured two judge HTTP sends,
one returned response and one completed coherence evaluation (score 5).
That response identifies GPT-5.5, default tier, 1,418 prompt tokens and 163
completion tokens (including 52 reasoning tokens), with no cached input.
Under the saved public Global standard list-price assumptions, that single
response estimates to USD 0.01198; this is neither billed cost nor the run total.
The second request has no returned receipt; its outcome, tokens and cost remain
unknown. Earlier J395 judge usage and J349 target uncertainty remain separate.
No adherence or conversation aggregate completion is claimed for J424.

The pinned SDK requested a second authentication audience inside the bounded
evaluator window. Before a separately reconciled future attempt, preflight
both Cognitive Services and Foundry AI scopes on the same expiry-aware cached
credential before creating paid-call intent. Preserve the existing intent and
all original journals; the attempt must not be blindly replayed. The detailed
private reconciliation is `.artifacts/t19/J424-reconciliation.md`.

### Tracing failure and correction, 2026-12-15

J445 verified the existing Application Insights connection read-only and acquired
the three required Entra scopes. It created one workshop external-agent version
and received one Claude Haiku 5.5 response: 753 input and 350 output tokens,
including 201 thinking tokens. The response stopped at `max_tokens`; its configured
Claude price estimate is USD 0.0002503, not a billed receipt. No complete draft,
ingestion result, Insights analysis or negative probe is claimed. The registration,
HTTP response and observed usage remain in the private journal; its pending answer
cannot be replayed automatically. No existing Azure resource was modified.

The same run exposed a setup defect: the Azure Monitor exporter parsed an invalid
ambient connection string despite receiving the project's explicit connection.
The Microsoft distribution caught the error and continued with a provider lacking
that exporter. The current correction explicitly constructs the Entra-authenticated
Azure Monitor exporter using the project connection, then supplies its processor
through the Microsoft distribution's supported `span_processors` option. The
distribution creates and installs the provider with tracing enabled and its own
Azure Monitor management disabled. Exporter initialization errors stop setup
before registration or inference; the helper restores ambient connection settings
and requires a fresh kernel. Version 1.6.0 adds console trace export on this route,
so the helper explicitly enables it. Console output contains the same selectively
redacted synthetic spans as Azure export. Logging, metrics, automatic content
capture and SDK statistics are disabled. The isolated actual-SDK check passed in
14.37 seconds with Microsoft OpenTelemetry 1.6.0, Azure Monitor exporter 1.0.0b61,
OTel SDK 1.45.3 and Anthropic instrumentation 0.63.1. It observed the real distro
creating the installed provider and attaching the explicit processor, checked
ambient restoration and fresh-kernel rejection, and denied all network and
credential access. No spans or cloud requests were made. Live ingestion and
Insights remain pending (T24).

The bounded Claude requests in notebooks 53, 55 and 56 now explicitly disable
thinking while preserving their existing output-token and cost limits. This
addresses the observed output-budget consumption; it does not turn truncated
answers into acceptable evidence.

The stalled round-four review was localized to the first unsupported-temperature
unit case importing Anthropic on Windows, before its mocked client or helper call.
J450 retained the import stack and timed out; no network-call defect was found.
The earlier correction introduced 90-second per-test traceback-and-exit guards.
J460 verified that timeout exit and cancellation in isolated subprocesses, then
passed all **134 focused tests in 27.90 seconds** and scoped Ruff on the native
Python 3.13 runtime. Those receipts describe the earlier guard behavior and are
focused checks, not a full isolated publication gate.

The current hard deadline is off by default. Set
`FSIWS_T19_HARD_TEST_DEADLINE=1` only for isolated local triage to opt into
traceback-and-process-exit behavior. It ends the entire interpreter, not only the
stalled test. Shared full gates use their job timeout so a T19 fixture does not
terminate pytest and discard its normal reporting. This change does not repair
the Windows import delay. Actual subprocess controls passed for the shared default
(no forced exit), opt-in expiry (exit 1 with a stack), and cancellation after a
passing test. The 134 existing focused tests passed in 38.62 seconds with the
hard guard unset; the additional real-SDK test passed separately in 14.37 seconds.
Scoped Ruff passed. A follow-up added explicit processor ownership checks for
distro failure after provider installation, preservation of unrelated providers,
and the O5 GPT-5.5 model floor. The complete focused batch then passed **145 tests
in 61.18 seconds**, including the real-SDK subprocess check, with scoped Ruff
and all three timeout controls passing. Final isolated repository gates are
recorded separately.

### Reconciled continuation attempt, 2026-12-15

J453 passed 13 offline integrity checks, and J457 verified the original Claude
answers and retained judge result. The separately reviewed J462 continuation
acquired both authentication scopes before creating its intent, then stopped
at an evaluator-constructor integrity check. It recorded no evaluator invocation,
model HTTP send, new response or score. The attempt therefore supplies no new
evaluation result. Its intent and all predecessor receipts remain intact; the
earlier unmatched request's outcome and cost remain unknown. The pinned SDK adds
type and API-version fields to a shared configuration dictionary; the private
proxy's stricter comparison then rejects the second constructor. A separately
prepared correction and actual-SDK offline check are required before another
reviewed attempt. The
USD 1 judge planning allowance is cumulative across these attempts, not reset
per attempt, and is not a billing cap or billed-cost receipt.
