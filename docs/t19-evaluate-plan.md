# T19: evaluate, observe and improve

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Implement the approved upgrade plan's evaluation pillar in catalog modules 41–44.
Under the lead's 2026-12-15 acceptance rule, catalog modules become `built` when
their specs are generated and the lab contract and offline repository gates pass.
Uncompleted service paths are labelled **live run pending (T24)**. T24 owns the
sequential live runs, and release v0.2.0 remains gated on them. A locally passing
helper test is not cloud validation; prior partial results and failures remain evidence.

| Notebook | Acceptance criteria | Deliverable and evidence |
|---|---|---|
| 53 | Instrument a bounded synthetic Claude call with Microsoft OpenTelemetry and Anthropic instrumentation; register an external agent; request Agent Insights using a GPT-5.5-or-later judge; redact captured content by default | `tracing_lab.py`, notebook 53, run sheet, SDK/source audit, dated live receipt |
| 54 | Evaluate synthetic Meridian conversations with built-in evaluators and an FSI safety rubric, including multi-turn input; identify the independent GPT judge | `evaluation_lab.py`, notebook 54 and run sheet; current validation uses local SDK scores, while cloud rubric/conversation support retains the T9 prerequisite failure |
| 55 | Exercise a Claude local callback on Python 3.13; retain the cloud agent target implementation and its separate prerequisite/evidence boundary | `redteam_lab.py`, notebook 55 and run sheet; current validation needs scored local attacks, while cloud support remains unverified under the lead disposition |
| 56 | Compare optimizer candidates against held-out Meridian data; require ASSERT and ACS evidence in the separate governance environment and an explicit human approval before release | `release_gate_lab.py`, governance runner, notebook 56, run sheet, fail-closed tests and live candidate evidence |

Each notebook must satisfy all 20 contract items in `CONTRIBUTING.md`, use shared
configuration/authentication/budget helpers, record cleanup inventory, and cite
adapted MIT/Apache sample paths and commit hashes in `NOTICE.md`. Public evidence
uses placeholders. Orchestration and source-audit receipts stay in `.artifacts/t19/`;
notebook receipts use `.artifacts/evaluate/` (53), `.artifacts/nb54/` (54),
`.artifacts/nb55/` (55) and `.artifacts/56-release-gate/` (56). All are gitignored.

Current model policy: Claude targets use Opus, Sonnet or Haiku 5.5 or later;
GPT controls and judges use GPT-5.5 or later. Older model receipts may be retained
only as clearly labelled historical evidence.

## Ownership and sequence

1. Three disjoint implementation slices own tracing, evaluation/red teaming, and
   release gating. Each has a separate AgentBus child task. The T19 owner integrates
   catalog, compatibility, source citations, folder guidance and concept material.
2. Verify SDK interfaces and source licenses before writing runnable calls.
3. Run focused tests for budgets, privacy, held-out separation and fail-closed gates.
4. T24 executes bounded live paths against the project mapped by this repository.
   Do not retry live notebook runs within T19; preserve its existing receipts and
   hand off the remaining validation, including uncertain-operation reconciliation.
   Discover an existing GPT-5.5-or-later judge deployment read-only first. The
   optimizer separately requires a model its service supports: select GPT-5.5 or
   later within the documented GPT generation-5 range. Judge eligibility does not establish
   optimizer support.
   If a compatible deployment is absent, add a new `fsiws-` deployment without
   changing an existing deployment. Record the action, intended undo and cleanup
   owner through AgentBus before use.
   Reuse an existing Application Insights connection read-only. If none exists,
   create `fsiws-appi` and a new project connection additively; record both resource
   IDs, ownership and intended removal in the cleanup inventory and decision log.
   Do not replace any existing project connection or change existing resources.
   Disable automatic prompt capture; only explicitly redacted synthetic content
   may leave the process. No resource deletion is part of a notebook.
5. Build eligible notebooks and generated documentation, run all applicable repo
   gates, inspect rendered notebook content, and request independent review.
6. Respond to every finding, verify fixes, and commit only scoped files after the
   checks pass. Publication and completion require actual evidence and agreement.

## Cost controls and release authority

The implemented per-notebook limits below supersede the initial $0.50 Claude
and $5 service planning estimates. Application-owned Claude requests and notebook
56's GPT calls have finite request counts and bounded output tokens. Notebook 54's
SDK judge limits and retries remain SDK-controlled. Current submitted units are:

- 53: one disabled monitor and one on-demand Insights analysis.
- 54: five local SDK evaluator invocations over one two-turn conversation: two
  coherence, two FSI task-adherence and one conversation coherence aggregate.
  The aggregate evaluates both turns, for six judge requests before SDK retries.
  No cloud evaluation object is created.
- 55: one local scan requesting one risk category, one objective and Baseline,
  with a 300-second timeout and at most eight serial Claude callback attempts.
  SDK risk-subtype expansion can create more than one attack. No cloud target
  job is submitted. The source-only cloud extension requests one Base64 strategy
  and one turn, but has no verified objective-count cap; resolve that limit before
  any future cloud execution.
- 56: local mode compares one authored proposal with the baseline using four
  Claude and four GPT calls plus one Claude negative probe. Optimizer mode instead
  permits one job, two training items and one non-baseline candidate. The SDK
  exposes no separate iteration cap. Both modes preserve a disjoint held-out set.

Cloud evaluation source retains its two-job design for a project with reachable
storage. It is not the current live route. Save operation receipts before polling
and reconcile uncertain submissions before any retry; local SDK call receipts
must also be retained when only part of an evaluation completes.

| Notebook | Locally enforced estimate | Service planning allowance |
| --- | --- | --- |
| 53 | $0.10, two Claude requests including the negative probe | $1 for Insights and ingestion |
| 54 | $0.05, three Claude requests including the negative probe | $1 for local SDK remote judging; no cloud job submitted |
| 55 | $0.10, eight serial callback attempts, plus a separate $0.01 negative-probe guard | $1 for service attack generation and judges; no cloud target job submitted |
| 56 | $0.20 shared across four Claude calls, four GPT calls and one negative probe | Local mode: no optimizer charges; optimizer mode: at most $1 estimate and $1.20 combined planning allowance |

These allowances are not server-enforced spending caps:
service-managed judge tokens and telemetry ingestion may not be fully reported.
Record the selected model, current price assumptions, submitted units, actual
usage when returned, and any unmetered charges separately. An unavailable price
or missing service meter must be explicitly identified, never reported as zero
or hidden inside the Claude estimate. A measured per-run dollar ceiling remains
an acceptance requirement or an explicitly documented contract limitation.

Notebook 56 defaults to `not released` in unattended runs. A human approval is
an explicit recorded decision bound to the candidate and evidence digest; it is
never generated by a model or inferred from passing tests. Automated validation
tests the deny path without waiting for Kapil or fabricating his approval.

Multi-turn evaluation's GA/preview conflict and the optimizer's GA/limited-preview
conflict remain visible in notebook text and compatibility rows. If the project
cannot execute optimization, notebook 56 retains a validation and candidate-release
hold; its offline publication does not establish optimizer support. An authored or
simulated candidate is not a substitute for optimizer evidence.

## Tracing implementation and offline triage

Notebook 53 uses the Microsoft OpenTelemetry distribution to create and install
the provider through its supported `span_processors` option. The helper constructs
the Entra-authenticated Azure Monitor exporter explicitly so initialization errors
stop setup before registration or inference. Distro-managed Azure Monitor export
is off, tracing is enabled, and console tracing is explicitly enabled because
version 1.6.0 adds it on this route. Console and Azure export receive the same
selectively redacted synthetic spans. Logging, metrics, automatic content capture
and SDK statistics are disabled. The real-SDK wiring check passed with zero network
or credential calls on 2026-12-15; it does not establish a completed live trace.

The hard per-test timeout is off by default. `FSIWS_T19_HARD_TEST_DEADLINE=1`
opts into the 90-second traceback-and-process-exit guard only for isolated local
triage. Shared full gates rely on their job deadline, preserving normal pytest
reporting instead of terminating the suite from a T19 fixture.

## Initial evidence state

### Lead disposition, 2026-12-15

T9 measured cloud evaluation and cloud red-team failures at project storage,
before target invocation; T15 confirmed the tenant restriction also affects new
storage. The lead directed T19 to avoid repeating those cloud probes. Validate
notebook 54 with local `azure-ai-evaluation` evaluators and the verified GPT-5.5
judge, notebook 55 with the local callback, and notebook 56 with local held-out
results. Preserve complete cloud implementations and unit tests, and cite the
T9 request receipts rather than inventing a successful cloud run. Project storage
must be reachable by Foundry through trusted-service public access or a correctly
network-secured project with private endpoints. Notebook 53 tracing/Insights
still requires its complete live path in T24.

Notebook 56's local mode is an explicitly authored proposal comparison, not an
optimizer result. It retains an `optimizer_provenance_required` hold, and its
local validation alone cannot satisfy optimizer provenance or authorize release.

At the start of this run, all four catalog modules were `designed`, no T19 notebook
specs existed, and no T19 live evidence was recorded. Service availability, judge
deployment, telemetry connection and optimization support must be established by
read-only discovery and bounded probes, not inferred from the roadmap.
