# 13 - Evaluate, observe and improve

**Status:** designed. The pillar README and catalog reserve the learning path;
the new notebooks have not been built or live-validated.
**Read first:** [Safety and evaluation](08-safety-and-evaluation.md) and
[Foundry Agent Service](10-foundry-agent-service.md).

Meridian's model-risk team needs evidence for a release decision: what an agent
did, how it performed on hardship and complaint conversations, and where an
adversarial prompt defeated a control. The planned path connects Claude traces
to evaluation results and a human release decision under an SR 26-2 monitoring
scenario. It does not claim regulatory compliance.

## Keep the target, judge and release decision distinct

Claude can supply evaluation data or act as the target. Foundry's cloud
evaluation judge requires an Azure OpenAI GPT deployment; Agent Insights requires
GPT-5 or later. Registering an external Claude agent through OpenTelemetry traces
does not make Claude the judge.

Cloud evaluations combine different maturity levels: built-in and rubric
evaluators, multi-turn evaluation, and scheduled rules must each retain their
own status. The planned red-team lab exercises a local callback and a cloud
target. Successful setup will not substitute for recorded attack outcomes.

The optimizer requires a GPT or DeepSeek optimizer model; its use against a
hosted Claude target remains inferred and must be probed. The extension keeps a
held-out evaluation set and human approval after candidate generation. ASSERT
and ACS provide separate test and policy gates, not a platform guarantee that an
agent is safe.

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
| `foundry-agent-insights` | Partial | Partial | core<br>(taught in the main path) | GA SDK2.11; Claude target via traces, GPT-5+ judge required. Treat cost and data movement as separate prerequisites. |
| `foundry-agent-observability` | Partial | Partial | core<br>(taught in the main path) | OTel GenAI conventions through App Insights Agents; mixed GA/preview. Claude external-agent traces supported. |
| `foundry-agent-optimizer` | Conflicting sources | Conflicting sources | extension<br>(self-paced extension) | Book of News GA versus Learn limited preview. GPT5.x/DeepSeek optimizer; hosted Claude target inferred. Includes insights/skills/voice optimization variants. |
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

**No notebooks yet.** Modules 19 and 41 and 42 and 43 and 44 cover this area but are still `designed`, not `built` - see [the lab catalog](../config/lab-catalog.yaml). This document is the material that exists today; do not plan a delivery around a notebook that is not here.

<!-- END GENERATED: notebooks -->

See the planned sequence in
[Evaluate, observe and improve](../15-evaluate-observe-improve/README.md).
The catalog's notebook reservations are not executable acceptance evidence.

## Running this in practice

This is preparation guidance. Each implemented lab must add measured outcomes,
its live-run evidence and a facilitator run sheet before delivery.

### Prerequisites and cost ceiling

Prepare Entra access, Application Insights, synthetic evaluation conversations
and a supported GPT judge. Red teaming needs the redteam extra on Python 3.13 or
earlier; the release-gate extension uses the separate governance environment.
Budget target calls, judge calls and trace ingestion independently. No measured
per-lab ceiling is available until the live runs are recorded.

### Data classification

Use synthetic customer conversations and adversarial fixtures. Prompts and tool
results can appear in traces; control trace content and retention before export.
Preview PII redaction is an additional control, not permission to send real
customer data into a workshop trace.

### Minimum live path and safe stop point

No new live path is published yet. The first checkpoint will be one correlated
trace and an inspectable evaluation result on synthetic data. Stop before any
candidate is promoted; promotion requires the held-out results and a human
decision.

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
