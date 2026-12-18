[Workshop hub](https://dhangerkapil.github.io/foundry-claude-workshop/) · [Workshop guide](https://dhangerkapil.github.io/foundry-claude-workshop/guide/)

# 🤖 Claude on Microsoft Foundry - Immersion Workshop

Hands-on notebooks for building AI systems with **Anthropic Claude models
running on Microsoft Foundry** - the Messages API, the Claude Agent SDK, and
Claude agents registered in Foundry Agent Service.

The included scenarios cover complaint triage, KYC onboarding, 10-K risk
analysis, card-fraud alerts, claims review, credit memos, and trade surveillance.
They are concrete examples of patterns that transfer to other industries. Every
dataset is synthetic.

> **Version 0.2.0 is a release candidate.** As of 18 December 2026,
> 60 of 62 exercises are accepted, including 50 on service log evidence.
> In 39, demonstrate through step 5. The credit draft failed its review label
> check. Hold 52 because the service did not report Claude usage.
> See the [validation report](WORKSHOP-VALIDATION-REPORT.md) and
> [deployment requirements](docs/compatibility.md) before planning a session.

---

## Table of contents

- [🚀 Start here](#start-here)
- [🎯 Why this workshop exists](#why-this-workshop-exists)
- [🚧 Workshop scope and boundaries](#workshop-scope-and-boundaries)
- [🗂️ Repository structure](#repository-structure)
- [⚡ Key concepts in 60 seconds](#key-concepts-in-60-seconds)
- [🛠️ Getting started](#getting-started)
- [🗺️ Learning path](#learning-path)
- [⚠️ Claude capability coverage in Microsoft Foundry](#claude-capability-coverage-in-microsoft-foundry)
- [📊 The capacity problem, stated plainly](#the-capacity-problem-stated-plainly)
- [🔐 Authentication: Entra ID only](#authentication-entra-id-only)
- [🧩 Example use cases](#example-use-cases)
- [🧰 Troubleshooting](#troubleshooting)
- [✅ How this repository stays current](#how-this-repository-stays-current)
- [🤝 Contributing](#contributing)
- [📄 Licence and attribution](#licence-and-attribution)

---

## Start here

Read before you run. The concepts come first because a notebook that works is
not the same as a notebook you understand.

| Step | Go to | Time |
| --- | --- | --- |
| 1. 🧭 Understand the landscape | [docs/README.md](docs/README.md) - the concept index | 20 min |
| 2. 📘 Read one deep dive | [docs/01-models-and-hosting.md](docs/01-models-and-hosting.md) | 15 min |
| 3. ⚙️ Set up and verify | [00-setup/README.md](00-setup/README.md) | 30 min |
| 4. ▶️ Run the first notebook | [`01-messages-api/01-hosting-and-capacity-probe.ipynb`](01-messages-api/01-hosting-and-capacity-probe.ipynb) | 20 min |
| 5. 🧪 Follow the learning path | [Learning path](#learning-path) below | 2 days |

Facilitators delivering this to a room: start with
[docs/facilitator/README.md](docs/facilitator/README.md).

## Why this workshop exists

Most Claude material assumes you call `api.anthropic.com`. Most Foundry material
assumes you call an OpenAI model. The interesting problems live in the overlap,
and that overlap is where teams lose weeks:

- Which Claude features actually work when the model is hosted on Azure, and
  which return `400` by design?
- How do you authenticate when your bank has disabled API keys?
- Claude ships no embeddings model, so what does a RAG architecture look like?
- Which of the *three* integration paths should you use, and why?

This workshop answers those with runnable notebooks, dated evidence, and a
maintained compatibility matrix.

## Workshop scope and boundaries

It will not tell you Claude on Foundry is a drop-in replacement for Claude on
Anthropic. It is not. Among the capabilities tracked, a substantial number are
degraded or absent on Azure-hosted deployments, and some of those are
load-bearing for real designs. The matrix names them.

The workshop is maintained as a living resource. Current coverage is measured by
`scripts/check_coverage.py`:

<!-- BEGIN GENERATED: completeness -->
| | Count |
| --- | ---: |
| Capabilities documented in the matrix | 163 of 163 |
| Capabilities exercised in a runnable notebook | 97 of 163 |
| Modules built, with notebooks you can run | 39 of 39 |
| Modules specified but not yet built | 0 |
| Legacy module IDs re-homed or covered elsewhere | 11 |
| Matrix rows verified by a live probe rather than by reading docs | 24 |
<!-- END GENERATED: completeness -->

The matrix includes planned capabilities as well as the shipped material.
**Designed modules are not runnable labs.** The generated counts above separate
documented coverage from notebook coverage; the catalog reserves future notebook
names without publishing them. See the [planned pillar folders](docs/README.md#planned-pillar-folders)
for the Ignite additions and their prerequisites.

Legacy module IDs are counted separately. Re-homed modules and topics covered
by another built module do not represent duplicate future notebooks.

Nothing here is production guidance. These are PoC and MVP patterns intended to
be reviewed by your own architecture and risk functions before they go anywhere
near a customer system.

## Repository structure

<!-- BEGIN GENERATED: structure -->
<!-- Regenerate with: python scripts/render_readme.py -->

```
.
|-- 00-setup/                         Environment, auth and the preflight check
|-- 01-messages-api/                  5 notebooks - what you are running, and how to call it
|-- 02-prompting-and-context/         4 notebooks - prompt contracts, caching order, long context
|-- 03-structured-outputs/            4 notebooks - JSON you can hand to a downstream system
|-- 04-documents-and-citations/       4 notebooks - images, PDFs and native citations
|-- 05-model-behaviour/               4 notebooks - thinking, streaming, caching, token limits
|-- 06-tool-use/                      4 notebooks - tool loops with a human approval gate
|-- 07-safety-and-evaluation/         4 notebooks - injection, PII, grounding, refusals
|-- 08-claude-agent-sdk/              4 notebooks - the Claude Code harness as a library
|-- 09-foundry-agent-service/         3 notebooks - agents registered inside Foundry
|-- 10-claude-advanced/               1 notebooks - claude advanced
|-- 11-tools-mcp-and-skills/          3 notebooks - tools, mcp and skills
|-- 12-knowledge-and-iq/              4 notebooks - knowledge and iq
|-- 13-agent-framework-and-workflows/ 4 notebooks - agent framework and workflows
|-- 14-hosted-and-voice-agents/       4 notebooks - hosted and voice agents
|-- 15-evaluate-observe-improve/      4 notebooks - evaluate, observe and improve
|-- 16-secure-and-govern/             3 notebooks - secure and govern
|-- 17-operate-and-cost/              2 notebooks - operate and cost
|-- 18-capstone/                      1 notebooks - capstone: front door to examiner
|-- docs/
|   |-- README.md                     Concept index - read before you run
|   |-- 01..15-*.md                   15 capability deep dives
|   |-- compatibility.md              What works, what does not, and how we know
|   |-- governance/                   Residency, data handling, responsible AI, threat model
|   |-- facilitator/                  Running this as a workshop
|   `-- delivery/                     Cost model, cleanup, lab tenant setup
|-- src/fsi_workshop/                 Shared helpers every notebook imports
|-- data/                             Synthetic example datasets and JSON schemas
|-- config/                           Capability matrix, lab catalogue, known issues
|-- notebooks_src/                    Notebook sources - edit these, not the .ipynb
|-- scripts/                          Build, render and validation tooling
`-- tests/                            Contract tests that keep docs and source aligned
```

One notebook folder per capability, named after the deep dive that explains it, so `docs/04-structured-outputs.md` and `03-structured-outputs/` are the same subject. Notebooks are numbered `01` to `62` across the whole repository, so the number alone tells you the running order.

**Which SDK does each folder use?**

| Folder | SDK | Runs where |
| --- | --- | --- |
| `01-messages-api/` | `anthropic` | Your machine, against the Foundry inference endpoint |
| `02-prompting-and-context/` | `anthropic` | Your machine, against the Foundry inference endpoint |
| `03-structured-outputs/` | `anthropic` | Your machine, against the Foundry inference endpoint |
| `04-documents-and-citations/` | `anthropic` | Your machine, against the Foundry inference endpoint |
| `05-model-behaviour/` | `anthropic` | Your machine, against the Foundry inference endpoint |
| `06-tool-use/` | `anthropic` | Your machine, against the Foundry inference endpoint |
| `07-safety-and-evaluation/` | `anthropic` | Your machine, against the Foundry inference endpoint |
| `08-claude-agent-sdk/` | `claude-agent-sdk` | Your machine, but through the Claude Code harness |
| `09-foundry-agent-service/` | `azure-ai-projects` | **Inside Foundry** - persistent resources; usage-based charges |
| `10-claude-advanced/` | `anthropic` | Your machine, against the Foundry inference endpoint |
| `11-tools-mcp-and-skills/` | `anthropic, azure-ai-projects, agent-framework, mcp` | Your machine and Foundry project tools; persistent toolboxes and skills |
| `12-knowledge-and-iq/` | `anthropic, azure-search-documents, azure-ai-projects, azure-ai-contentunderstanding` | Your machine, AI Search and Content Understanding; optional facilitator IQ services |
| `13-agent-framework-and-workflows/` | `agent-framework-anthropic, agent-framework-core, agent-framework-a2a` | Your machine, against the Foundry inference endpoint; A2A servers run in memory, no port is opened |
| `14-hosted-and-voice-agents/` | `azure-ai-projects, anthropic, claude-agent-sdk, agent-framework-foundry-hosting` | Inside Foundry and Voice Live; persistent agents and active-session compute charges |
| `15-evaluate-observe-improve/` | `azure-ai-projects, microsoft-opentelemetry, opentelemetry-instrumentation-anthropic, azure-ai-evaluation` | Your machine and Foundry evaluation services; telemetry and judge usage charges |
| `16-secure-and-govern/` | `anthropic, azure-ai-projects, claude-agent-sdk; separate governance environment` | Your machine, a dedicated Audit-policy scope and optional AI Gateway |
| `17-operate-and-cost/` | `anthropic, azure-ai-projects` | Your machine, Claude inference and the optional model router |
| `18-capstone/` | `anthropic, azure-ai-projects, agent-framework-core` | Across the workshop services; reuses the previous pillar resources |

The Claude Agent SDK and Foundry Agent Service are separated because they are genuinely different surfaces, not different topics. `08-claude-agent-sdk/` still points `ANTHROPIC_BASE_URL` at the same inference endpoint the first seven folders use - it is a harness on your laptop. `09-foundry-agent-service/` calls the Foundry *project* endpoint instead, and leaves persistent agent resources behind. Hosted compute is charged only during active sessions, including its warm timeout, and then deprovisions; Code Interpreter has separate session billing. It is the only folder with a cleanup ownership obligation: see [docs/delivery/cleanup.md](docs/delivery/cleanup.md).

<!-- END GENERATED: structure -->

The [planned pillar folders](docs/README.md#planned-pillar-folders) extend this
published structure. Their READMEs describe the scenarios and SDKs; notebooks
will appear only after implementation and validation.

## Key concepts in 60 seconds

| Term | What it means here |
| --- | --- |
| **Microsoft Foundry** | The Azure platform hosting the model. Claude is called through a Foundry endpoint, not `api.anthropic.com`. |
| **Hosted on Azure vs Hosted on Anthropic** | Two different products behind similar names. Some Claude features exist only on one. Notebook 01 proves which you are on. |
| **Messages API** | Anthropic's native request format. `messages`, `system`, `tools`, `max_tokens`. Not the OpenAI chat format. |
| **Entra ID auth** | Keyless authentication with a refreshing token provider. No API key anywhere in this repo. |
| **Tool use** | Claude returns a `tool_use` block; *your* code executes it and returns a `tool_result`. The model never runs anything itself. |
| **Prompt caching** | Marking a stable prefix as cacheable so repeat calls bill a cheaper cache read. Ordering decides whether it works at all. |
| **Adaptive thinking** | Current Claude models take `thinking.type: "adaptive"` plus `output_config.effort`. The legacy `"enabled"` shape is rejected. |
| **Claude Agent SDK** | The harness behind Claude Code, usable as a library. Brings its own loop, tools, permissions and sessions. |
| **Foundry Agent Service** | Foundry's own agent runtime. Claude models can back an agent there, with server-side tools and Toolbox. |
| **Hosted agent** | Your own container running in Foundry with a managed identity, instead of Foundry's built-in loop. |

Longer versions of each, with evidence: [docs/README.md](docs/README.md).

## Getting started

**Prerequisites:** Python 3.13 recommended (3.11–3.14 supported),
[uv 0.13.13](https://docs.astral.sh/uv/getting-started/installation/), Azure CLI, a Foundry resource with at least one
Claude deployment, and an Entra identity holding a Foundry inference role.

### Option A - Dev container

Open the repository in VS Code and choose **Reopen in Container**. The
[.devcontainer](.devcontainer/devcontainer.json) definition installs Python 3.13,
Azure CLI with Bicep, azd with the Foundry extension, Node 22, and the locked
workshop dependencies. You still need `az login`.

### Option B - Local setup

```bash
git clone <this-repo> && cd foundry-claude-workshop

uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

cp .env.example .env                                # then edit
cp config/models.example.yaml config/models.yaml    # then edit

az login
python -m fsi_workshop.cli preflight
```

Select `.venv` as the Python interpreter and notebook kernel in VS Code.
The `dev` dependency group is included by default; `--all-extras` installs the
notebook and lab SDKs. Red teaming requires Python 3.11–3.13 and is skipped on
3.14. Governance tools use the separate [governance environment](governance/README.md).
If your package mirror requires pip, use the
[hashed requirements fallback](requirements/README.md).

### Verify before you start

`preflight` is the gate. It checks identity, roles, deployments, quota headroom
for your class size, package versions, and that no API-key variable is set, and
it prints a remediation line for anything that fails. **Do not start notebook 01
until it is green.**

```bash
python -m fsi_workshop.cli preflight --class-size 15   # capacity check for a cohort
python -m fsi_workshop.cli validate-config             # config only, no network
python -m fsi_workshop.cli run-live-smoke              # one real Claude call
python -m fsi_workshop.cli generate-data               # rebuild synthetic datasets
```

`scripts/workshop.ps1` and `scripts/workshop.sh` wrap the above plus every
validation script, so there is one entry point rather than eight:

```bash
./scripts/workshop.sh gates       # every offline gate: lint, tests, notebooks, matrix, links
./scripts/workshop.sh preflight   # LIVE - ends with one real model call
./scripts/workshop.sh audit       # what actually ran, from .artifacts/executed/
```

<!-- BEGIN GENERATED: known-issues -->
Before delivering, read
[`config/known-issues.yaml`](config/known-issues.yaml). It records what is
currently broken or substituted, with an expiry date on every entry so nothing
becomes permanent folklore. **0 of the 17 entries are currently `blocking`**, and
review their documented workarounds. A contract test keeps that count synchronized with
the source register.
<!-- END GENERATED: known-issues -->

## Learning path

Notebooks are numbered in the order you should run them. Each assumes the
previous one's setup. You can stop at the end of any phase and have something
coherent.

<!-- BEGIN GENERATED: learning-path -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

### Phase 1 - Ground yourself

What you are actually running, and how to talk to it. 5 notebooks, about 80 minutes.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`01-hosting-and-capacity-probe.ipynb`](01-messages-api/01-hosting-and-capacity-probe.ipynb) | Which Claude am I actually running, and what does it cost me? | Bank architecture review board |
| [`02-first-call.ipynb`](01-messages-api/02-first-call.ipynb) | Your first Entra-authenticated Claude call on Microsoft Foundry | Customer-service complaint classification |
| [`03-token-counting.ipynb`](01-messages-api/03-token-counting.ipynb) | Count tokens before you spend on Microsoft Foundry | Customer-service complaint classification |
| [`04-failure-modes.ipynb`](01-messages-api/04-failure-modes.ipynb) | Failure modes that do not look alike | Customer-service complaint classification |
| [`05-improving-the-prompt.ipynb`](01-messages-api/05-improving-the-prompt.ipynb) | Improve the complaint triage prompt | Customer-service complaint classification |

### Phase 2 - Control the output

Make Claude produce something a downstream system can consume. 8 notebooks, about 3 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`06-prompt-contracts.ipynb`](02-prompting-and-context/06-prompt-contracts.ipynb) | Prompt contracts for grounded risk analysis | 10-K risk-factor analysis |
| [`07-cache-ordering.ipynb`](02-prompting-and-context/07-cache-ordering.ipynb) | Cache ordering: stable text first or no cache hit | 10-K risk-factor analysis |
| [`08-long-context.ipynb`](02-prompting-and-context/08-long-context.ipynb) | Needle-in-context retrieval method | 10-K risk-factor analysis |
| [`09-regression-cases.ipynb`](02-prompting-and-context/09-regression-cases.ipynb) | Regression cases for prompt drift | 10-K risk-factor analysis |
| [`10-json-from-prompt.ipynb`](03-structured-outputs/10-json-from-prompt.ipynb) | JSON from a prompt contract | KYC onboarding extraction |
| [`11-tool-schema-enforcement.ipynb`](03-structured-outputs/11-tool-schema-enforcement.ipynb) | Tool schema enforcement for KYC extraction | KYC onboarding extraction |
| [`12-enums-and-validation.ipynb`](03-structured-outputs/12-enums-and-validation.ipynb) | Enums, required fields and one validation retry | KYC onboarding extraction |
| [`13-batch-extraction.ipynb`](03-structured-outputs/13-batch-extraction.ipynb) | Batch KYC extraction with a budget guard | KYC onboarding extraction |

### Phase 3 - Feed it real documents

Vision, PDFs and citations, plus the behaviour and cost controls. 8 notebooks, about 3.3 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`14-vision-and-images.ipynb`](04-documents-and-citations/14-vision-and-images.ipynb) | Vision input with a base64 image | Insurance claim documents and bank filing citations |
| [`15-pdf-documents.ipynb`](04-documents-and-citations/15-pdf-documents.ipynb) | PDF document blocks on the Foundry endpoint | Insurance claim documents and bank filing citations |
| [`16-citations.ipynb`](04-documents-and-citations/16-citations.ipynb) | Native citations over a filing excerpt | Insurance claim documents and bank filing citations |
| [`17-search-result-blocks.ipynb`](04-documents-and-citations/17-search-result-blocks.ipynb) | Search result blocks, and the citations-on-user-text 400 | Insurance claim documents and bank filing citations |
| [`18-thinking-and-effort.ipynb`](05-model-behaviour/18-thinking-and-effort.ipynb) | Adaptive thinking and effort | Fraud operations and credit-risk workloads |
| [`19-streaming.ipynb`](05-model-behaviour/19-streaming.ipynb) | Streaming messages | Fraud operations and credit-risk workloads |
| [`20-prompt-caching-measured.ipynb`](05-model-behaviour/20-prompt-caching-measured.ipynb) | Prompt caching measured on a 10-K excerpt | Fraud operations and credit-risk workloads |
| [`21-token-counting-and-limits.ipynb`](05-model-behaviour/21-token-counting-and-limits.ipynb) | Token counting and shared limits | Fraud operations and credit-risk workloads |

### Phase 4 - Give it tools and test it

Tool loops with a human gate, then adversarial testing. 8 notebooks, about 3.4 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`22-client-tools.ipynb`](06-tool-use/22-client-tools.ipynb) | Client-side tools for card-fraud alert triage | Card-fraud alert triage |
| [`23-parallel-and-tool-choice.ipynb`](06-tool-use/23-parallel-and-tool-choice.ipynb) | Parallel tool use and tool choice for fraud triage | Card-fraud alert triage |
| [`24-approval-before-action.ipynb`](06-tool-use/24-approval-before-action.ipynb) | Approval before action for fraud tools | Card-fraud alert triage |
| [`25-tool-errors-and-limits.ipynb`](06-tool-use/25-tool-errors-and-limits.ipynb) | Tool errors and turn ceilings | Card-fraud alert triage |
| [`26-prompt-injection.ipynb`](07-safety-and-evaluation/26-prompt-injection.ipynb) | Prompt injection in complaint triage | Consumer banking assistant |
| [`27-pii-and-redaction.ipynb`](07-safety-and-evaluation/27-pii-and-redaction.ipynb) | PII redaction and two-sided input checks | Consumer banking assistant |
| [`28-grounding-and-citation-eval.ipynb`](07-safety-and-evaluation/28-grounding-and-citation-eval.ipynb) | Grounding and citation evaluation for complaint answers | Consumer banking assistant |
| [`29-refusals-and-safe-completion.ipynb`](07-safety-and-evaluation/29-refusals-and-safe-completion.ipynb) | Refusals and safe completion handling | Consumer banking assistant |

### Phase 5 - Build agents

The Claude Agent SDK, then agents registered in Foundry itself. 7 notebooks, about 3.8 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`30-agent-sdk-on-foundry.ipynb`](08-claude-agent-sdk/30-agent-sdk-on-foundry.ipynb) | Claude Agent SDK on Microsoft Foundry | KYC and fraud case review |
| [`31-custom-tools-and-mcp.ipynb`](08-claude-agent-sdk/31-custom-tools-and-mcp.ipynb) | Streaming client and in-process MCP tools | KYC and fraud case review |
| [`32-permissions-and-hooks.ipynb`](08-claude-agent-sdk/32-permissions-and-hooks.ipynb) | Permissions, hooks and sandbox boundaries | KYC and fraud case review |
| [`33-sessions-and-subagents.ipynb`](08-claude-agent-sdk/33-sessions-and-subagents.ipynb) | Sessions, plugins and subagents | KYC and fraud case review |
| [`34-claude-agents-in-foundry.ipynb`](09-foundry-agent-service/34-claude-agents-in-foundry.ipynb) | Claude agents in Foundry Agent Service | Card fraud triage desk |
| [`35-toolbox-and-skills.ipynb`](09-foundry-agent-service/35-toolbox-and-skills.ipynb) | Toolbox and Skills for Claude agents | Grounded fraud pattern lookup |
| [`36-hosted-claude-agent.ipynb`](09-foundry-agent-service/36-hosted-claude-agent.ipynb) | Hosted agents: bring your own Claude runtime | Surveillance analyst assistant on a managed identity |

### Phase 6 - Claude advanced

Beta Claude features for long agent runs on Hosted on Azure - compaction, task budgets, server-held threads and per-message effort - measured on a synthetic credit case file under a cost ceiling. 1 notebooks, about 45 minutes.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`37-long-running-claude.ipynb`](10-claude-advanced/37-long-running-claude.ipynb) | Long-running Claude: compaction, task budgets, threads and effort | S04: Credit memo and covenant monitoring |

### Phase 7 - Tools, MCP and skills

Versioned toolboxes, skills and read-only banking MCP. 38 and 40 accepted. Stop after step 5 in 39 because the credit draft failed its review label check. 3 notebooks, about 2.5 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`38-foundry-toolbox-for-claude.ipynb`](11-tools-mcp-and-skills/38-foundry-toolbox-for-claude.ipynb) | Foundry Toolbox for Claude | S16/S05: Payment exceptions and card-fraud triage |
| [`39-foundry-skills-over-mcp.ipynb`](11-tools-mcp-and-skills/39-foundry-skills-over-mcp.ipynb) | Foundry Skills served to Claude over MCP | S04/S06: Credit memo and SAR narrative drafting |
| [`40-read-only-banking-mcp.ipynb`](11-tools-mcp-and-skills/40-read-only-banking-mcp.ipynb) | Read-only banking MCP with an approval policy | S16: Payment disputes and treasury investigations |

### Phase 8 - Knowledge and IQ

Search, permission filters, loan intake and a local Web IQ provenance exercise. 4 notebooks, about 3.5 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`41-foundry-iq-claude-citations.ipynb`](12-knowledge-and-iq/41-foundry-iq-claude-citations.ipynb) | Foundry IQ evidence to Claude citations | S09: Policy and procedure Q&A |
| [`42-document-level-acls.ipynb`](12-knowledge-and-iq/42-document-level-acls.ipynb) | Need-to-know retrieval with document ACLs | S09: Permission-aware policy and procedure Q&A |
| [`43-loan-kyc-content-understanding.ipynb`](12-knowledge-and-iq/43-loan-kyc-content-understanding.ipynb) | Loan and KYC evidence with confidence gates | S03/S02: Loan packet intake and KYC review |
| [`44-web-iq-adverse-media.ipynb`](12-knowledge-and-iq/44-web-iq-adverse-media.ipynb) | Web IQ boundaries: local provenance exercise | S02/S10: EDD screening and regulatory-change monitoring |

### Phase 9 - Agent Framework and workflows

Agent Framework agents on Claude with middleware, an AML-to-SAR workflow with checkpoints and analyst approval, a skills harness with an advisor gate, and A2A KYC delegation with Agent Framework A2AAgent. 4 notebooks, about 4.2 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`45-agent-framework-claude.ipynb`](13-agent-framework-and-workflows/45-agent-framework-claude.ipynb) | Microsoft Agent Framework with Claude on Foundry | S09: Loan-policy assistant |
| [`46-aml-sar-workflow.ipynb`](13-agent-framework-and-workflows/46-aml-sar-workflow.ipynb) | AML alert to SAR draft: a workflow with a human decision and checkpoints | S06: AML investigation and SAR drafting |
| [`47-harness-research-assistant.ipynb`](13-agent-framework-and-workflows/47-harness-research-assistant.ipynb) | A harness agent with skills: research and portfolio-risk assistant | S13: Research and portfolio-risk review |
| [`48-a2a-kyc-orchestration.ipynb`](13-agent-framework-and-workflows/48-a2a-kyc-orchestration.ipynb) | 48 (extension) - A2A: a KYC orchestrator with sanctions and adverse-media agents | S02/S15: KYC specialist coordination and mandate-bound negotiation |

### Phase 10 - Hosted and voice agents

Hardened hosting, payment sweeps, durable memory and a card-lost voice hotline. 49 to 51 accepted, including 50 on service log evidence. Hold 52 for missing Claude usage. 4 notebooks, about 3.8 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`49-hardened-hosted-claude.ipynb`](14-hosted-and-voice-agents/49-hardened-hosted-claude.ipynb) | Harden a hosted Claude payment reviewer | S05/S14: Fraud triage and trade surveillance |
| [`50-routines-human-approval.ipynb`](14-hosted-and-voice-agents/50-routines-human-approval.ipynb) | Schedule a payment-exception sweep for human review | S16: Scheduled payment-exception sweep |
| [`51-resilient-case-agent.ipynb`](14-hosted-and-voice-agents/51-resilient-case-agent.ipynb) | Resume a durable AML case with qualified memory | S06: Long-running AML case investigation |
| [`52-cascaded-claude-voice.ipynb`](14-hosted-and-voice-agents/52-cascaded-claude-voice.ipynb) | Cascaded Claude voice with host-enforced step-up | S08/S07: Lost-card hotline and sanctions-wire escalation |

### Phase 11 - Evaluate, observe and improve

Trace and evaluate Claude, test adversarial behavior, and prepare a held-out release decision. 4 notebooks, about 3.8 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`53-claude-tracing-insights.ipynb`](15-evaluate-observe-improve/53-claude-tracing-insights.ipynb) | Trace Claude and inspect Agent Insights | S20: Agent-estate observability and model-risk evidence |
| [`54-cloud-fsi-evaluations.ipynb`](15-evaluate-observe-improve/54-cloud-fsi-evaluations.ipynb) | Evaluate Claude responses with a GPT judge | S01/S19: Complaint handling and suitability review |
| [`55-red-team-claude.ipynb`](15-evaluate-observe-improve/55-red-team-claude.ipynb) | Red-team a Claude complaint agent | S20: Adversarial assurance of the agent estate |
| [`56-release-gate.ipynb`](15-evaluate-observe-improve/56-release-gate.ipynb) | Release gate: optimizer candidates and a held-out set | S06/S20: AML release approval and model-risk evidence |

### Phase 12 - Secure and govern

Enforce payment maker-checker policy outside the model, audit agent identity and approved models, and design gateway token and MCP controls. 3 notebooks, about 2.2 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`57-runtime-policy-acs-hooks.ipynb`](16-secure-and-govern/57-runtime-policy-acs-hooks.ipynb) | Runtime policy as code around Claude: Agent Control Specification and hooks | S16: Payment maker-checker controls |
| [`58-agent-identity-approved-models.ipynb`](16-secure-and-govern/58-agent-identity-approved-models.ipynb) | Agent identity and approved-model governance for Claude | S20: Identity and approved-model controls for the agent estate |
| [`59-ai-gateway-claude.ipynb`](16-secure-and-govern/59-ai-gateway-claude.ipynb) | AI Gateway in front of Claude: token limits, metrics and MCP governance | S20: Governed model and MCP access |

### Phase 13 - Operate and cost

Estimate cost per case and test quota and fallback behavior. 2 notebooks, about 1.5 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`60-claude-router-cost-per-case.ipynb`](17-operate-and-cost/60-claude-router-cost-per-case.ipynb) | Claude model router and cost per case | S20: Agent-estate FinOps and model selection |
| [`61-quota-resilience-fallback.ipynb`](17-operate-and-cost/61-quota-resilience-fallback.ipynb) | Quota, resilience and fallback for Claude | S08: Peak-load contact-centre resilience |

### Phase 14 - Capstone: front door to examiner

One anchor customer from onboarding to the examiner evidence pack and a board export, reusing the earlier labs' helpers. 1 notebooks, about 1.5 hours.

| Notebook | What you build | Example scenario |
| --- | --- | --- |
| [`62-front-door-to-examiner.ipynb`](18-capstone/62-front-door-to-examiner.ipynb) | Capstone: from front door to examiner | S01-S20: Tidewater Provisions onboarding through the examiner evidence pack |

**Total: 62 notebooks, about 38.5 hours of facilitated hands-on time**, plus 30 minutes of setup. That is a two-day workshop, or a self-paced month of lunchtimes.

<!-- END GENERATED: learning-path -->

## Claude capability coverage in Microsoft Foundry

Coverage differs by hosting type and changes as the platform evolves. The
current evidence is maintained as machine-readable data in
[`config/compatibility.yaml`](config/compatibility.yaml) and rendered to
[docs/compatibility.md](docs/compatibility.md) by
`python scripts/render_matrix.py`. Never hand-edit the rendered file.

Recurring themes to expect:

- **Hosted-on-Azure and Hosted-on-Anthropic are different products.** Code
  execution, the Files API, the Agent Skills API, and programmatic tool calling
  are Anthropic-hosted only. Most return `400` on an Azure-hosted deployment;
  Skills creation returned `500` in the reference project, which is recorded as
  an observed diagnostic finding rather than the documented response.
- **Use the parameters supported by the selected 5.5 deployment.** The current
  `anthropic` 2.x method signature omits `temperature` and `top_k`, so passing
  them raises `TypeError` before a request leaves your machine. The recorded
  Haiku 5.5 probe also rejected `temperature` over raw HTTP. Use adaptive
  thinking and `output_config.effort` where supported; notebook 18 checks the
  selected models explicitly.
- **Structured outputs and citations are mutually exclusive.** Use the two-pass
  cite-then-structure pattern.
- **There is no built-in content filter on a Claude model deployment.** Direct
  calls need application-layer controls; Foundry separately documents preview
  RAI guardrails for hosted agents.
- **Claude has no embeddings model.** RAG pairs Claude with a separate Foundry
  embeddings deployment.
- **Extended thinking is non-deterministic.** The same input may or may not
  return a `thinking` block. Never index `content[0]` and assume you know what
  it is.
- **Agent Skills exist twice, differently.** Anthropic's Agent Skills API is
  Anthropic-hosted only. Foundry has its own skills surface, which is preview and
  currently returns `500` on create in our reference project. The hosted agents
  therefore ship their skills **inside the container** as `SKILL.md` files. The
  Claude Agent SDK finds them only at `.claude/skills/<name>/SKILL.md`, and fails
  silently to general knowledge if they are anywhere else.
- **A hosted agent's failures are mostly silent.** A missing data-plane role, a
  skills directory in the wrong place, or reading the wrong status field all
  produce either a bare `500` or a confident wrong answer.

Each of these is taught as a **negative test**: a cell you run that fails on
purpose, so you recognise the error when it happens in your own build.

## The capacity problem, stated plainly

Microsoft Foundry enforces three independent Claude rate limits: **requests per
minute (RPM), uncached input tokens per minute (ITPM), and output tokens per
minute (OTPM)**. Which limit binds first depends on the workload.

A single Messages API exercise sends roughly 2,000 uncached input tokens.
Twelve learners pressing Run at the same moment consume 12 RPM and about 25,000
ITPM. On the reference Sonnet deployment, RPM remains below its limit while
ITPM reaches 125%, so input tokens bind first for this exercise. Short,
high-frequency requests can bind on RPM; output-heavy requests can bind on
OTPM.

| Reference deployment | Observed RPM | Observed input-token limit |
| --- | ---: | ---: |
| Sonnet | 20 | 20,000 ITPM |
| Opus | 40 | 40,000 ITPM |

The deployment resource returned the RPM and input-token allocation shown
above. For output-heavy workloads, also check the current subscription-tier
OTPM in [Microsoft Learn](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/claude-models?tabs=pay-go#rate-limits-by-subscription-type).

### Historical Agent SDK measurements (2026-08-30)

These token counts and costs were measured on the earlier deployments below.
For the December Opus 5.5 cold and warm sessions, see the [new measurements](WORKSHOP-VALIDATION-REPORT.md#cost-and-capacity).

| Path | Deployment | Uncached input | Cache read | Cost |
| --- | --- | ---: | ---: | ---: |
| Messages API | sonnet-5 | ~300 | 0 | ~$0.001 |
| Agent SDK, **cold** session, no tools | opus-5 | 2 (+17,742 cache write) | 0 | **$0.1123** |
| Agent SDK, **warm** session, same directory | opus-5 | 2 | 17,742 | **$0.0101** |

The Claude Code harness ships a large system prompt and tool schema on every cold
session. On the next session in the same working directory it arrives as a cache
read instead.

So the capacity problem is real but narrow: **it is concentrated entirely in
simultaneous cold starts.** The cache is `ephemeral_5m`, so a break makes the
room cold again. Whether one learner's cache warms another's session was **not**
verified - plan as though everyone pays their own cold start.

### Plan the current Agent SDK session

Stagger starts, choose an approved 5.5 deployment with the headroom preflight
reports, and keep the segment continuous. Preflight treats insufficient headroom as a **failure**, not a
warning, because discovering it live in front of a customer is the worst
possible time. Mitigations are in the
[facilitator guide](docs/facilitator/README.md).

## Authentication: Entra ID only

Executable notebooks use Microsoft Entra ID. There is **no API key** in
`.env.example`, and that is deliberate.

The reference resource for this workshop has `disableLocalAuth: true`, so keys
are rejected at the platform. That is the configuration most banks land on. More
importantly, `ANTHROPIC_FOUNDRY_AUTH_TOKEN` and `ANTHROPIC_FOUNDRY_API_KEY` take
**precedence** over the Azure credential chain in the Anthropic SDK. A stray
value in either means your code silently stops exercising keyless auth while
still appearing to work. Preflight fails on a non-empty value for exactly that
reason.

Tokens expire in about an hour, so notebooks pass a **refreshing token
provider**, never a captured token string. Details and the rejected alternatives
are in [docs/authentication.md](docs/authentication.md).

## Example use cases

Every notebook uses a concrete synthetic domain scenario rather than a generic
chatbot. The examples happen to use regulated financial workflows, but the
Claude and Foundry patterns are industry-neutral. The mapping from business
problem to notebook, and the adaptation notes for bringing your own use case,
are in [USE-CASES.md](USE-CASES.md).

Governance material an enterprise risk function will ask for - data residency, data
handling, responsible AI, and a threat model - is in
[docs/governance/](docs/governance/).

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `401` or `403` on the first call | Missing data-plane role, or `az login` not run | `python -m fsi_workshop.cli preflight` names the missing role |
| `429` immediately, whole room | RPM, ITPM, or OTPM saturation from simultaneous starts | Stagger starts; see [the capacity problem](#the-capacity-problem-stated-plainly) |
| `TypeError` on `temperature` | `anthropic` 1.0.0 removed it from the signature | Remove the parameter; current models reject it anyway |
| `400` on a feature that works on `api.anthropic.com` | Hosted-on-Azure does not have it | Check [the matrix](docs/compatibility.md) |
| Empty `text` with HTTP 200 | `max_tokens` truncation | Read `stop_reason`, not `content[0]` |
| Agent SDK cannot find a skill | Skills load only from `.claude/skills/<name>/SKILL.md` | Move the directory; failure is silent |

If it is not here, check [`config/known-issues.yaml`](config/known-issues.yaml)
and [.github/SUPPORT.md](.github/SUPPORT.md).

## How this repository stays current

A living workshop needs scheduled, reproducible revalidation. These checks are
mechanical:

- `.ipynb` files are **build artefacts**. Sources are plain Python in
  `notebooks_src/`; `python scripts/build_notebooks.py` regenerates them and
  `--check` fails CI if any is stale. Notebook JSON is unreviewable in a diff.
- The compatibility matrix, the concept deep dives and this README's tables are
  all **generated** from `config/`. Hand-editing them fails CI.
- Every relative link in every markdown file is resolved by
  `scripts/check_links.py`.
- Contract tests assert the docs match the data, not that the prose sounds
  plausible.

Run everything with `./scripts/workshop.ps1 gates`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The short version: edit
`notebooks_src/**/*.py` rather than `.ipynb`, edit `config/*.yaml` rather than the
rendered markdown, and run the gates before opening a pull request.

## Licence and attribution

Licensed under the [MIT Licence](LICENSE). Third-party notices are in
[NOTICE.md](NOTICE.md). Security policy:
[.github/SECURITY.md](.github/SECURITY.md). Code of conduct:
[.github/CODE_OF_CONDUCT.md](.github/CODE_OF_CONDUCT.md).

Claude and the Claude Agent SDK are products of Anthropic. Microsoft Foundry is
a Microsoft product. This workshop is an independent teaching resource and is
not an official product of either company.
