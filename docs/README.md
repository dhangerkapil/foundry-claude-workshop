# Workshop overview: Claude on Microsoft Foundry

**Read this before you install anything.** It explains what you are about to learn, what
the platform actually gives you, what it takes away, and the order to work through the
material. It takes about 15 minutes and it will save you more than that later.

Nothing on this page requires a subscription, a terminal or a login.

---

## 1. What this workshop is

A hands-on workshop for building with **Anthropic's Claude models on Microsoft Foundry**,
taught through concrete domain scenarios: complaint triage, KYC extraction, 10-K risk
analysis, first-notice-of-loss review, card-fraud triage, credit-memo review, and
transaction surveillance. The examples are transferable to other industries.

It is aimed at engineers and architects who will build a **PoC or MVP** on this stack and
have to defend the design to someone else - a risk function, an architecture review board,
a customer's security team.

**What you will be able to do at the end**

- Call Claude through Foundry with Entra ID and no API key anywhere.
- Choose correctly between the three development paths, and say why the other two are wrong
  for your use case.
- Predict which Claude features will work on your deployment before you write code, and
  prove it rather than assume it.
- Build a tool-using agent with an approval boundary a risk reviewer will accept.
- Put a number on cost and latency instead of a feeling.

**What this workshop is not.** It is not a Claude prompt-engineering course; Anthropic's own
documentation does that better and is linked throughout. It is not a Foundry platform
overview. It is not a route to a production deployment - every scenario here is sized as a
PoC, and the gap between a working PoC and a regulated production workload is not something
a workshop closes.

---

## 2. Executive summary

Most vendor material tells you what a platform can do. The most useful thing to know about
Claude on Foundry is what it **cannot** do, because that is what forces a design change late
and expensively.

This repository tracks **100 capabilities** across the Claude model API, the Claude Agent
SDK, Microsoft Agent Framework and the Foundry platform, each with a status per hosting
type, the evidence behind it, and the date it was last checked.

As of the last full review, on **Hosted on Azure**:

| Status | Count |
| --- | ---: |
| Native - works as documented | 49 |
| Partial - works with a documented limitation | 16 |
| Preview - available but prerelease | 8 |
| Conflicting sources - primary sources disagree | 5 |
| Not documented - current first-party documentation does not establish support | 4 |
| **Missing - not available, plan around it** | **18** |

**Twelve capabilities behave differently depending on hosting type.** Nine are worse on
Azure. Three are better on Azure, all in Foundry Agent Service, which has no Anthropic-hosted
equivalent.

The nine you give up by choosing Azure hosting:

| Capability | On Azure | On Anthropic |
| --- | --- | --- |
| `code-execution` | Missing (400 by design) | Native |
| `programmatic-tool-calling` | Missing (400 by design) | Native |
| `agent-skills-api` | Missing (observed 500, not the documented 400) | Preview |
| `files-api` | Missing (400 by design) | Preview |
| `web-fetch` | Conflicting sources | Native |
| `web-search` | Partial (one pinned tool version) | Native |
| `vision-and-pdf` | Partial (base64 or URL only, no `file_id`) | Native |
| `document-content-blocks` | Partial (no `file_id` sources) | Native |
| `image-input-sources` | Partial (no `file_id` images) | Native |

Four of those - code execution, programmatic tool calling, the Skills API and the Files API -
are the same architectural decision seen four times: **Foundry does not run Anthropic's
server-side container.** Anything that depends on it is unavailable. Knowing that one fact
predicts all four.

A further set is missing on **both** hosting types and is worth knowing before you promise
anything:

- `message-batches-api` - the 50% batch discount does not exist on Foundry. Any cost
  comparison against the direct Claude API must say so.
- `rate-limit-headers` - Anthropic's `anthropic-ratelimit-*` headers are not returned, so
  retry logic that reads them **degrades silently**. You implement backoff yourself.
- `claude-embeddings` - Anthropic ships no embeddings model at all. Every RAG design is a
  mixed-model architecture: Claude for reasoning, a separate Foundry model for embeddings.
- `foundry-content-filtering` - Foundry provides no deployment-time content filter for
  Claude. Guardrails are your application's job.
- `server-side-fallback` - build client-side fallback instead.

**What you get in exchange.** Entra ID authentication with no static API key to leak, Azure
RBAC, one billing relationship and MACC eligibility, Azure Monitor and Cost Management, and
Foundry Agent Service - which has no Anthropic-hosted counterpart.

This is a trade, not an upgrade. Whether it is the right trade depends on whether your
design needs anything in the list above. Work that out before you build, which is what the
deep dives in section 4 are for.

---

## 3. What is actually available

### Models

Claude on Foundry has **two hosting types**, and they are not interchangeable:

| | Hosted on Azure (version 2) | Hosted on Anthropic (version 1) |
| --- | --- | --- |
| Where inference runs | Azure infrastructure, Anthropic-operated | Anthropic infrastructure |
| Data | Prompts and completions stay in Azure; usage metadata and safety-flagged content egress | May be processed outside Azure |
| Regions | 9 (`centralus`, `eastus`, `eastus2`, `northcentralus`, `southcentralus`, `westcentralus`, `westus`, `westus3`, `swedencentral`) | `eastus2` and `swedencentral` only |
| Server-side container features | Unavailable | Available |

The portal label is not authoritative. The confirmed way to tell which one you are on is to
check quota consumption: a pool named `AIServices.GlobalStandard.claude-opus-5.Azure` is
Azure-hosted; the same name without the `.Azure` suffix is Anthropic-hosted. notebook 01 walks
through this.

**A documentation scope mismatch worth knowing now.** A current Microsoft Learn page states that
"Claude models are only available in East US 2 and Sweden Central". That is true only for
Anthropic-hosted deployments. A learner who reads it will wrongly abandon a working
`westus3` deployment.

**Model availability is not uniform, and code that assumes it is will break:**

- Opus 5, Opus 4.8 and Sonnet 5 use a **newer tokenizer** producing roughly 30% more tokens
  for the same text than Sonnet 4.6 and earlier. A flat correction factor applied across a
  mixed fleet gives you a wrong cost model.
- Those same models accept **adaptive thinking only** and reject the legacy
  `thinking.type: enabled` with a 400. Haiku 4.5 is the reverse: extended-thinking only, and
  it rejects adaptive with a 400. There is no single migration rule.
- Those same models **reject non-default `temperature`, `top_k` and `top_p`**. A tutorial
  that sets `temperature=0` fails with a 400.

### Quota

Quota is subscription-scoped and tier-dependent. Two facts cause the most confusion:

- **Free Trial quota is zero** across all listed model and deployment-type combinations.
  Such a subscription fails with a *quota* error, not a *permission* error, which sends
  people looking in the wrong place entirely.
- Since 2026-05-07, Global Standard deployments of the same model and version **share one
  pool across all regions** in a subscription. Deploying to another region is not extra
  capacity.

Pay-as-you-go gives Opus 5 and Sonnet 5 40 RPM / 40K input TPM. That is enough for one
person working through the labs and **not** enough for a synchronized cohort hitting the
same call at the same moment. Facilitators should read
[the facilitator guide](../docs/facilitator/README.md) before scheduling.

### Cost

Billing is in CCU: **100 CCU = $1.00 USD**, so one CCU is one cent. Charged in arrears,
MACC-eligible, no prepaid credits. Azure Cost Management shows a single aggregated CCU line;
per-model detail is in the Foundry portal.

Working through the entire core track costs a few dollars of inference. The cost that
actually catches people is **teardown**: deleting a Foundry account without `--purge` holds
its TPM quota for up to 48 hours. Run a workshop twice in two days on one subscription
without purging and the second one fails for reasons that look nothing like the cause. The
teardown command is `azd down --force --purge`.

---

## 4. The capability deep dives

Read these next. They are the "what can Claude do, and does it work here" layer, one
document per area. Each one ends with **Notebooks that exercise this** - a generated index
of the exact notebooks that practise the area, with a link to each one.

You do not have to read all eleven. Read [Models and hosting](01-models-and-hosting.md) and
[The Messages API](02-messages-api.md), then whichever areas match what you are building.

| # | Area | What it covers | Run |
| --- | --- | --- | --- |
| 01 | [Models and hosting](01-models-and-hosting.md) | The two hosting types, auth, RBAC, quota, regions, billing, teardown | notebook 01 |
| 02 | [The Messages API](02-messages-api.md) | The call everything else is built on - shape, history, stop reasons, sampling, tokens | notebooks 02-05 |
| 03 | [Prompting and context](03-prompting-and-context.md) | Prompt caching, cache invalidation, context editing, compaction, memory | notebooks 06-09 |
| 04 | [Structured outputs](04-structured-outputs.md) | Schema-valid JSON, strict tool use, and why citations conflict with it | notebooks 10-13 |
| 05 | [Documents, vision and citations](05-documents-and-citations.md) | PDFs, images, citation blocks, the two-pass cite-then-structure pattern | notebooks 14-17 |
| 06 | [Model behaviour](06-model-behaviour.md) | Adaptive thinking, effort, streaming, and the 4.7+ breaking change | notebooks 18-21 |
| 07 | [Tool use](07-tool-use.md) | Client tools, parallel calls, server-side tools, MCP connector | notebooks 22-25 |
| 08 | [Safety and evaluation](08-safety-and-evaluation.md) | Refusals, the missing content filter, evaluating grounding | notebooks 26-29 |
| 09 | [The Claude Agent SDK](09-agent-sdk.md) | The agent loop, permissions, hooks, subagents, skills, sessions | notebooks 30-33 |
| 10 | [Foundry Agent Service](10-foundry-agent-service.md) | Claude agents in Foundry, Toolbox over MCP, hosted agents | notebooks 34-36 |
| 11 | [Microsoft Agent Framework](11-agent-framework.md) | Multi-agent orchestration against Claude | roadmap - no notebooks |

Every capability table in those documents is generated from
[`config/compatibility.yaml`](../config/compatibility.yaml), and every notebook index
from [`config/lab-catalog.yaml`](../config/lab-catalog.yaml) plus each notebook's own
title. Both are checked in CI, so they cannot quietly drift. The prose around them is
written by hand.

---

## 5. The three development paths

There are three ways to build on Claude on Foundry. Picking the wrong one wastes a day.

| Path | What it is | Choose it when | Labs |
| --- | --- | --- | --- |
| **Anthropic Messages API** | `POST /anthropic/v1/messages` using the Anthropic SDK pointed at Foundry. Same SDK as the direct Claude API, different base URL and auth. | You are porting existing Claude code, or you want the widest Claude API surface. | notebooks 01-29 |
| **Claude Agent SDK** | Anthropic's agent harness pointed at Foundry. Adds the agent loop, a bounded working directory, permission modes and hooks. | You are building a multi-step autonomous workflow, not a single call. | notebooks 30-33 |
| **Foundry Agent Service** | Foundry's own agent runtime with Claude behind it, plus Toolbox over MCP and hosted agents. | You want Foundry-native agents, project-level management, or to deploy your own runtime as a managed container. | notebooks 34-36 |

REJECTED: building against `api.anthropic.com` directly for enterprise work, because it
bypasses Azure RBAC and networking controls and requires a static API key - a
credential-management burden and a leak risk.

REJECTED: teaching the legacy `/assistants` surface in Foundry Agent Service. A live probe
showed it accepts a Claude agent at create time and then fails the **run** with
`invalid_deployment`; an identical GPT control run succeeded, isolating the cause to the
model. The recorded probe used GPT-4o, while notebook 34 selects an available GPT deployment.
That is a late and confusing failure. Notebook 34 reproduces it deliberately and then
teaches the `/agents` surface, which works.

---

## 6. How to work through it

**The order is: this page, then the deep dives you need, then setup, then labs.** Setup is
where most of the friction lives, and it is much less frustrating when you already know what
you are setting up.

### Step 0 - now

Read this page. Skim [the compatibility matrix](compatibility.md) to
see the shape of what is tracked. Read the deep dives for the areas you care about.

### Step 1 - environment

[`00-setup/`](../00-setup/README.md). Roughly 30 minutes. Ends with a passing preflight
report and no secrets on disk. Do not skip preflight; it catches the failure modes that
otherwise surface as confusing errors thirty minutes into a lab.

Install with the notebook and agent extras, not just `[dev]`:

```
pip install -e ".[dev,notebooks,agent-sdk,agents]"
```

`.[dev]` alone installs no Jupyter, and every lab is a notebook.

### Step 2 - the core capabilities

Notebooks 01 to 29, across seven folders. This is the spine of the workshop, and each
folder maps one-to-one onto the deep dive that shares its name.

<!-- BEGIN GENERATED: folder-times-core -->
| Folder | Title | Example scenario | Notebooks | Time |
| --- | --- | --- | ---: | ---: |
| [`01-messages-api/`](../01-messages-api/README.md) | Architecture, hosting and the Messages API | Bank architecture review board, then complaint classification | 5 | 80 min |
| [`02-prompting-and-context/`](../02-prompting-and-context/README.md) | Prompting and context engineering | 10-K risk-factor analysis | 4 | 70 min |
| [`03-structured-outputs/`](../03-structured-outputs/README.md) | Structured outputs | KYC onboarding extraction | 4 | 110 min |
| [`04-documents-and-citations/`](../04-documents-and-citations/README.md) | Documents, vision and citations | Insurance first-notice-of-loss review | 4 | 85 min |
| [`05-model-behaviour/`](../05-model-behaviour/README.md) | Model behaviour and context efficiency | Contact-centre and credit-risk workloads | 4 | 115 min |
| [`06-tool-use/`](../06-tool-use/README.md) | Tool use | Card-fraud alert triage | 4 | 105 min |
| [`07-safety-and-evaluation/`](../07-safety-and-evaluation/README.md) | Safety and evaluation | Consumer banking assistant | 4 | 100 min |
<!-- END GENERATED: folder-times-core -->

### Step 3 - choose an agent surface

Both folders build agents, but on different runtimes. Do either, or both.

<!-- BEGIN GENERATED: folder-times-agents -->
| Folder | Notebooks | What you get |
| --- | --- | --- |
| [`08-claude-agent-sdk/`](../08-claude-agent-sdk/README.md) | 30 to 33 (4 notebooks, 125 min) | A least-privilege agent with a bounded working directory, reviewing a credit memo. Runs on your machine. |
| [`09-foundry-agent-service/`](../09-foundry-agent-service/README.md) | 34 to 36 (3 notebooks, 100 min) | Claude agents registered in a Foundry project, grounded on Azure AI Search over MCP, and your own runtime deployed as a hosted agent. |
<!-- END GENERATED: folder-times-agents -->

Notebook 36 is gated: it invokes hosted-agent containers that a facilitator must
deploy first with `python scripts/deploy_hosted_agent.py`; deployment needs
additional RBAC and takes minutes. Read
[`09-foundry-agent-service/README.md`](../09-foundry-agent-service/README.md) before starting,
and [docs/delivery/cleanup.md](delivery/cleanup.md) before you walk away.

**Total for everything built: 36 notebooks, about 14 hours 50 minutes of
notebook time, plus 30 minutes of setup.** That is a two-day workshop with a
disciplined agenda. A one-day delivery uses the facilitator's named golden path
rather than attempting every core notebook.

### Delivery formats

- **In-person or online, facilitated** - [facilitator guide](../docs/facilitator/README.md).
  Read the quota section before scheduling: a synchronized cohort can exhaust the
  reference Sonnet deployment's 20 RPM / 20,000 ITPM capacity; output-heavy
  exercises must also fit the separate OTPM limit.
- **Self-paced** - work through in the order above, against your own subscription.
- **Take-home** - [take-home track](../docs/take-home.md).

---

## 7. Current scope boundaries

These exclusions are deliberate and have defined reasons.

| Not covered | Why |
| --- | --- |
| Computer use and browser use toolsets | Explicitly unsupported for Claude on Foundry regardless of hosting type. |
| Fine-tuning | No Claude fine-tuning path exists on any primary source. We teach prompting, RAG, tools and evaluation instead. |
| Provisioned throughput | Only Global Standard and Data Zone Standard are documented. Do not promise reserved capacity. |
| Claude managed agents | A separate Anthropic hosted-agent product, distinct from the Claude Agent SDK. Explained, not built. |
| Fast mode | Claude API first-party only. |
| Cache diagnostics | `cache-diagnosis-2026-04-07` is Claude-API-only, so the caching lab teaches diagnosis from `usage` fields alone. |
| Sovereign cloud | Claude appears only in the Americas and Europe region tables. No claim is made. |

The Agent Framework, dedicated RAG, long-lived memory, standalone plugin,
observability, quota-resilience and capstone modules remain **roadmap material**.
They appear in [the lab catalog](../config/lab-catalog.yaml) with
`state: designed` so the gap is visible rather than implied. Some of their
concepts are exercised inside the 36 shipped notebooks, but the standalone
modules do not exist. Do not plan a delivery around them.

---

## 8. Why this is a living document

Foundry's Claude support moves. Between drafts of this material, structured outputs went GA
and the parameter moved from `output_format` to `output_config.format`; the 1M-context beta
header was removed; Sonnet 4.5 began rejecting requests over 200K that still carried it.
Material written as a snapshot would be wrong within a quarter and would not tell you which
part had gone stale.

So the facts live in [`config/compatibility.yaml`](../config/compatibility.yaml), where
each row carries its evidence, its source URLs, the date it was last verified and the date
it is next due for review. Every table in the compatibility matrix and in these deep dives is
generated from it, and CI fails if a generated table drifts. A weekly job re-probes every
source URL and opens an issue when one breaks.

**Rows past their review date are flagged as stale in the matrix rather than quietly
presented as current.** Check the date on a row before you rely on it.

Corrections are welcome and should change the YAML, never the generated markdown - see
[CONTRIBUTING](../CONTRIBUTING.md). A status change without new evidence and a new date is
not a correction, it is an opinion.

---

## Next

- Building something specific: read the deep dives in section 4.
- Ready to set up: [`00-setup/`](../00-setup/README.md).
- Just want the facts table: [the compatibility matrix](compatibility.md).
