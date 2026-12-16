# 13 - Evaluate, observe and improve

[Open the evaluation notebooks](../15-evaluate-observe-improve/README.md).

**Status:** notebook implementations and facilitator guidance are available;
**live run pending (T24)**. Catalog `built` status and offline acceptance do not
establish a successful service run. See the
[evidence ledger](probes/evaluate-observe-improve.md) for partial results and
failures. Release v0.2.0 remains gated on T24's sequential live validation.
**Read first:** [Safety and evaluation](08-safety-and-evaluation.md) and
[Foundry Agent Service](10-foundry-agent-service.md).

Meridian's model-risk team needs evidence for a release decision: what an agent
did, how it performed on hardship and complaint conversations, and where an
adversarial prompt defeated a control. The planned path connects Claude traces
to evaluation results and a human release decision under an SR 26-2 monitoring
scenario. It does not claim regulatory compliance.

```mermaid
flowchart LR
    D[Public synthetic Meridian data] --> C[Local Claude application]
    C --> T[Redacted spans in Application Insights]
    T --> I[GPT Agent Insights judge]
    C --> E[Local SDK evaluations and callback red teaming]
    E --> A[Human evidence review: default hold]
    C --> H[Separate held-out comparison]
    H --> G[ASSERT and ACS governance runtime]
    G --> A
```

The learner's machine reads synthetic Meridian data and calls Claude through
Microsoft Foundry using Entra ID. Microsoft OpenTelemetry creates the tracing
provider with an explicit Entra-authenticated Azure Monitor span processor.
Version 1.6.0 also emits console traces when distro-managed Azure Monitor export
is disabled; the notebook explicitly enables that output. Both destinations
receive the selectively redacted synthetic spans, with automatic content capture,
logging, metrics and SDK statistics disabled. The isolated real-SDK wiring check passed
with zero network or credential calls; live ingestion remains pending (T24). The intended live path sends those spans to the
connected Application Insights resource for analysis by a separate GPT judge. The local evaluation
SDK invokes a remote GPT judge; Azure also generates and judges callback attacks.
Their evidence informs human review alongside a separate held-out comparison.
The governance runtime checks retained candidate output before a human release
decision. Every stage produces text or JSON evidence, so the diagram is not
required to follow the flow. These are intended operations, not completed live
results; the evidence ledger records what has actually run.

## Keep the target, judge and release decision distinct

Claude 5.5-or-later models supply evaluation data or act as the workshop target.
The workshop selects GPT-5.5-or-later control and judge deployments; a service's
minimum support statement does not override that workshop model policy.
Registering an external Claude agent through OpenTelemetry traces does not make
Claude the judge.

Cloud evaluations combine different maturity levels: built-in and rubric
evaluators, multi-turn evaluation, and scheduled rules must each retain their
own status. Notebook 54 currently uses local coherence and aggregate FSI
task-adherence evaluators. Its conversation mode aggregates per-turn scores and
does not establish cloud conversation-level support. Notebook 55 runs a local
callback scan with portal upload disabled. Its cloud agent target remains a
source-only extension. Successful setup will not substitute for scored outcomes.

The validation tenant's project storage returns HTTP 403 before cloud evaluation
or cloud red-team targets run. See the [evaluation probe](probes/2026-12-15-eval-targets.md)
and [red-team probe](probes/2026-12-15-cloud-red-team.md). Do not repeat those jobs
here. A cloud-capable project needs storage reachable through trusted-service
public access or properly configured private endpoints, not only a role change.

For the optimizer, select GPT-5.5 or a later service-supported model within the documented GPT generation-5 range. Its use against a
hosted Claude target remains inferred and must be probed. The extension keeps a
held-out evaluation set and human approval after candidate generation. ASSERT
and ACS provide separate test and policy gates, not a platform guarantee that an
agent is safe. Explicit local mode evaluates an authored proposal with real
Claude/GPT calls and keeps `optimizer_provenance_required` in the release hold.
It does not replace optimizer evidence or authorize a candidate release. Notebook
publication under the offline acceptance rule does not remove that validation hold.

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**10 tracked capabilities in this area.**

On Hosted on Azure: 1 native, 4 partial, 2 preview, 2 custom work, 1 conflicting sources.

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `assert-acs-release-gates` | Custom work | Custom work | extension<br>(self-paced extension) | OSS callable-target tests and scorecards; separate governance environment because assert-ai and current Foundry SDKs conflict. |
| `azure-monitor-pii-redaction` | Preview | Preview | demo<br>(shown, not run by learners) | Preview redaction for captured prompts/traces; model-independent. Prefer not collecting sensitive content in the first place. |
| `foundry-agent-insights` | Partial | Partial | core<br>(taught in the main path) | GA SDK2.11; Claude target via traces, Workshop GPT-5.5+ judge required. Treat cost and data movement as separate prerequisites. |
| `foundry-agent-observability` | Partial | Partial | core<br>(taught in the main path) | OTel GenAI conventions through App Insights Agents; mixed GA/preview. Claude external-agent traces supported. |
| `foundry-agent-optimizer` | Conflicting sources | Conflicting sources | extension<br>(self-paced extension) | Book of News GA versus Learn limited preview. Workshop optimizer must be GPT-5.5 or later within the service-supported family; hosted Claude target inferred. Includes insights/skills/voice optimization variants. |
| `foundry-ai-red-teaming` | Custom work | Custom work | core<br>(taught in the main path) | Cloud agent target and local callback; scheduled runs preview. Claude callback integration inferred. Redteam environment requires compatible Python. |
| `foundry-audio-evaluators` | Partial | Partial | extension<br>(self-paced extension) | Announced voice evaluation; gpt-realtime judge required. Claude cascaded voice can be a target, not the audio judge. |
| `foundry-cloud-evaluations` | Partial | Partial | core<br>(taught in the main path) | Claude outputs/targets supported; Azure OpenAI GPT judge. Built-in and quality rubric GA; safety/task rubrics preview; multi-turn maturity conflicts; scheduled/continuous rules vary. |
| `foundry-external-agents` | Native | Native | core<br>(taught in the main path) | GA external agent registration; OTel gen_ai.agent.id identifies the Claude app on the Agent Framework invoke_agent span, not on the AnthropicFoundryClient chat span (probed locally). Registration alone does not evaluate it. |
| `foundry-human-annotation` | Preview | Preview | demo<br>(shown, not run by learners) | Preview annotation for Foundry agents only; checker sign-off demo. External-agent parity is not established. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Trace Claude end to end and inspect Agent Insights** - 45 min, 1 notebook(s). Example scenario: S20: Agent-estate observability and model-risk evidence.

| Notebook | What it covers |
| --- | --- |
| [`53-claude-tracing-insights.ipynb`](../15-evaluate-observe-improve/53-claude-tracing-insights.ipynb) | Trace Claude and inspect Agent Insights |

**Cloud evaluations with an FSI safety rubric** - 60 min, 1 notebook(s). Example scenario: S01/S19: Complaint handling and suitability review.

| Notebook | What it covers |
| --- | --- |
| [`54-cloud-fsi-evaluations.ipynb`](../15-evaluate-observe-improve/54-cloud-fsi-evaluations.ipynb) | Evaluate Claude responses with a GPT judge |

**Red-team a Claude agent** - 60 min, 1 notebook(s). Example scenario: S20: Adversarial assurance of the agent estate.

| Notebook | What it covers |
| --- | --- |
| [`55-red-team-claude.ipynb`](../15-evaluate-observe-improve/55-red-team-claude.ipynb) | Red-team a Claude complaint agent |

**Release gate with held-out evidence and human approval** - 60 min, 1 notebook(s). Example scenario: S06/S20: AML release approval and model-risk evidence.

| Notebook | What it covers |
| --- | --- |
| [`56-release-gate.ipynb`](../15-evaluate-observe-improve/56-release-gate.ipynb) | Release gate: optimizer candidates and a held-out set |

Also mapped to this area but not built: module 19.

**Total: 4 notebook(s), about 225 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

See the notebook sequence in
[Evaluate, observe and improve](../15-evaluate-observe-improve/README.md).
The catalog lists the teaching material; retained receipts establish its live results.

## Running this in practice

The four implementations have facilitator run sheets and local checks; complete
live outcomes remain required before delivery. A registered agent, queued job
or passing unit test is not evidence that a service evaluation completed.

### Prerequisites and cost ceiling

Prepare Entra access, Application Insights, synthetic evaluation conversations
and a supported GPT-5.5-or-later judge, with a Claude 5.5-or-later target. Notebook 55 needs the redteam extra and a fresh Linux or WSL Python 3.13
kernel; the release-gate extension uses the separate governance environment.
Budget target calls, judge calls and trace ingestion independently. No measured
per-lab ceiling is available until the live runs are recorded.

The local guards cap estimated requests at $0.10 for tracing, $0.05 for Claude
evaluation answers, $0.11 across red-team callback and negative-probe guards,
and $0.20 for release comparison calls. Notebooks 53-55 reserve separate $1
service planning allowances. Notebook 54 makes five SDK evaluator invocations,
corresponding to six judge requests before SDK-controlled retries; its judge
token limits remain SDK-controlled. Notebook 56 local mode uses only its $0.20
guard. Its optional optimizer path requires a complete estimate of at most $1
before one job with one non-baseline candidate; the SDK exposes no iteration cap.
Neither estimate nor polling timeout caps Azure billing. Missing service usage
is explicitly unmetered.

### Restarting and interpreting results

Preserve the operation receipt before polling. On an uncertain network outcome,
inspect the saved operation ID instead of generating another job. Notebook 53
requires its own trace ID to appear in ingestion, and Insights must analyze
traces. Notebook 54 rejects errored or unscored items. Notebook 55 distinguishes
a measured refusal from a callback transport failure. Notebook 56 seals its
held-out set before optimization and binds approval to all evidence digests.
A stale approval, unavailable policy runtime or missing result keeps it on hold.

### Data classification

Use synthetic customer conversations and adversarial fixtures. Prompts and tool
results can appear in traces; control trace content and retention before export.
Preview PII redaction is an additional control, not permission to send real
customer data into a workshop trace.

### Minimum live path and safe stop point

Live run pending (T24). Each notebook identifies a local checkpoint
before remote inference or service submission. Stop there when its prerequisites
or cost controls are unavailable. A completed local evaluation or callback scan
does not validate its cloud extension. The release exercise always retains the
default human-review hold and never promotes a deployment; local mode also
retains the optimizer-provenance hold.

### Knowledge check

What evidence distinguishes an agent producing a fluent answer from an agent
passing the intended policy? Identify which model produced the answer and which
model scored it.

### Stretch challenge

Specify a release rule that rejects a quality improvement when the same
candidate regresses on a safety or permission test.

### Accessibility notes

Present trace steps and rubric scores in text tables alongside portal views.
Label pass, fail and untested outcomes explicitly; avoid colour-only verdicts.

## Sources

The [compatibility matrix](compatibility.md) records the planned capabilities,
per-capability evidence and verification dates.
Primary sources include [cloud evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation),
[Agent Insights](https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights)
and [agent optimizer](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview).

**Back to:** [Workshop overview](README.md) | [Compatibility matrix](compatibility.md)
