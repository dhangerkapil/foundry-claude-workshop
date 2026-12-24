# Workshop overview: Claude on Microsoft Foundry

**[Start with the 10-minute payment release challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/).**
A human requests release of Tidewater's synthetic $10,000 wire with zero
independent checkers. Assume screening, funds and duplicate checks have passed.
**Predict first: allow or deny, and why?** Check the result, then change one
input at a time. Compare the reasons and choose a human owner. The browser
exercise needs no sign-in, installation or Azure subscription. It makes no
payment and calls no model.

Already have the workshop environment? Run `python -m fsi_workshop.challenge`
from the repository root instead. Keep the browser download or the local
`.artifacts/payment-challenge/board-import.json` for the
[challenge board](https://dhangerkapil.github.io/foundry-claude-workshop/board/?workshop=challenge-a1).
Choose **Merge with my entries**, then **Import file**. Under **Tools, MCP and
skills**, open **TLS-002** to review the owner, date and evidence. The import
suggests follow-up; the team decides the status.

Continue to [Lab 57: payment controls](../16-secure-and-govern/57-runtime-policy-acs-hooks.ipynb)
and [Lab 62: examiner evidence](../18-capstone/62-front-door-to-examiner.ipynb),
or choose a different route in the [workshop guide](https://dhangerkapil.github.io/foundry-claude-workshop/guide/).
Leading the session? Use the [facilitator guide](facilitator/README.md).

---

## 1. What this workshop is

[Setup 00](../00-setup/README.md) and [62 numbered notebooks](../README.md#learning-path)
cover Claude on Microsoft Foundry. Engineers, architects and risk reviewers
can follow a synthetic banking case from intake to a human decision, test
what the host enforces and collect evidence for a design review. The labs
are prototypes, not production approvals.

---

## 2. Executive summary

Use three different sources for three different decisions:

| Question | Check | Example |
| --- | --- | --- |
| What can I work through? | [Published labs](../README.md#learning-path) and [coverage counts](../README.md#workshop-scope-and-boundaries) | A built notebook may use a local fixture, a separate service or both. |
| Does my deployment support it? | [Compatibility matrix](compatibility.md), including hosting version, evidence and date | Azure-hosted Claude supports specific web tool versions. Anthropic's server-side code execution is a different capability from Foundry Code Interpreter. |
| What was demonstrated? | [24 December 2026 rehearsal](delivery/customer-rehearsal.md) | Of 49 launches, 47 were recorded as executed. Hosting in 01 remained unverified, 48 was incomplete and 13 labs did not run. Execution is not a pass rate. |

### Delivery checks

These observations cover one authorized attempt per launched lab on `c2a4ae6`
only. Check your own outputs before drawing a conclusion.

| Run sheet | What happened on 24 December 2026 | What to check and do |
| --- | --- | --- |
| [39 · Skills](facilitator/run-sheets/39-foundry-skills-over-mcp.md) | Both revision 2 loads matched. The credit memo and SAR drafts each carried `DRAFT FOR HUMAN REVIEW`. | Check each load and each draft separately. Stop if either label is missing. A successful load does not guarantee a labelled draft. |
| [48 · Screening](facilitator/run-sheets/48-a2a-kyc-orchestration.md) | Both specialists responded before the simulated failure. The final parameter probe returned HTTP 429 instead of 400. | Keep the probe incomplete. Hand the case and specialist outcomes to a human analyst. Do not replay automatically. |
| [58 · Identity](facilitator/run-sheets/58-agent-identity-approved-models.md) | The committee draft omitted a confirmed fact: the agent had no approval rights. | Correct the note from the identity check before committee review. Publisher policy was Audit only. |
| [62 · Examiner pack](facilitator/run-sheets/62-front-door-to-examiner.md) | The hold note cited supplied sources and the SAR passed grounding. All nine upstream artifacts were missing in the isolated run. | Check each receipt locally, assign an owner and date for each gap, and leave board suggestions unreviewed until a person decides. |

The [18 December 2026 release report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
remains valid historical evidence. Its failed credit-draft label check in 39
and its service-log reconciliation in 52 belong to that release. Claude usage
remains unverified for both voice responses in the later Lab 52 rehearsal.

---

## 3. What is actually available

### Models

Claude on Foundry has **two hosting types**, and they are not interchangeable:

| | Hosted on Azure (version 2) | Hosted on Anthropic (version 1) |
| --- | --- | --- |
| Where inference runs | Azure infrastructure, Anthropic-operated | Anthropic infrastructure |
| Data | Prompts and completions stay in Azure; usage metadata and safety-flagged content egress | May be processed outside Azure |
| Regions | Depend on model, region and deployment SKU; check the current model table | Depend on model, region and deployment SKU; check the current model table |
| Anthropic server-side code execution | Not supported | Check model and tool support before use |

Check the deployed model's `model.version`, not its name. Where an agent
container runs is a separate choice from where model inference runs.
The workshop targets Opus, Sonnet and Haiku 5.5; check the selected model,
region, SKU and retirement dates in the [matrix](compatibility.md).
Notebook 01 checks hosting and capacity. Notebook 18 compares thinking and
effort on the configured deployments.

### Quota

Eligibility is not capacity. For live labs, check the subscription's
[Marketplace prerequisites](../00-setup/README.md), the learners' roles and
the actual request (RPM), input (ITPM) and output (OTPM) limits. Global
Standard deployments of the same model and version can share quota across
regions. Plan staggered starts using the [facilitator guide](facilitator/README.md).

### Cost

Use [recorded usage](../WORKSHOP-VALIDATION-REPORT.md#cost-and-capacity)
as an example, not a quote. Estimate inference separately from Search,
hosted compute, interpreter sessions, voice and document analysis. Assign
a [cleanup owner](delivery/cleanup.md) before provisioning. Closing a
notebook does not retire shared resources or stop all charges.

---

## 4. The capability deep dives

Choose a topic and follow its **Notebooks that exercise this** index. The
numbers in the first column identify guides; the last column gives the
notebook numbers, which can span several folders.

Start with [Models and hosting](01-models-and-hosting.md) and
[The Messages API](02-messages-api.md), then whichever areas match what you are building.

| # | Area | What it covers | Run |
| --- | --- | --- | --- |
| 01 | [Models and hosting](01-models-and-hosting.md) | The two hosting types, auth, RBAC, quota, regions, billing, teardown | notebook 01 |
| 02 | [The Messages API](02-messages-api.md) | The call everything else is built on - shape, history, stop reasons, sampling, tokens | notebooks 02-05 |
| 03 | [Prompting and context](03-prompting-and-context.md) | Prompt caching, cache invalidation, context editing, compaction, memory | notebooks 06-09 |
| 04 | [Structured outputs](04-structured-outputs.md) | Schema-valid JSON, strict tool use, and why citations conflict with it | notebooks 10-13 |
| 05 | [Documents, vision and citations](05-documents-and-citations.md) | PDFs, images, citation blocks, the two-pass cite-then-structure pattern | notebooks 14-17 |
| 06 | [Model behaviour](06-model-behaviour.md) | Thinking, effort, streaming, caching and long-running tasks | notebooks 18-21, 37 |
| 07 | [Tool use](07-tool-use.md) | Client tools, approvals, Toolbox, skills and MCP | notebooks 22-25, 38-40 |
| 08 | [Safety and evaluation](08-safety-and-evaluation.md) | Refusals, application controls and grounding | notebooks 26-29 |
| 09 | [The Claude Agent SDK](09-agent-sdk.md) | The agent loop, permissions, hooks, subagents, skills, sessions | notebooks 30-33 |
| 10 | [Foundry Agent Service](10-foundry-agent-service.md) | Project agents, hosted runtimes, routines, memory and voice | notebooks 34-36, 49-52 |
| 11 | [Microsoft Agent Framework](11-agent-framework.md) | Workflow checkpoints, human decisions and in-memory A2A | notebooks 45-48 |
| 12 | [Knowledge and IQ](12-knowledge-and-iq.md) | Authorized retrieval, document extraction and local Web IQ provenance | notebooks 41-44 |
| 13 | [Evaluate, observe and improve](13-evaluate-observe-improve.md) | Claude targets, GPT judges, traces and release gates | notebooks 53-56 |
| 14 | [Secure and govern](14-secure-and-govern.md) | Runtime policy, agent identity and local gateway checks | notebooks 57-59 |
| 15 | [Operate and cost](15-operate-and-cost.md) | Routing eligibility, cost per case, resilience and capstone | notebooks 60-62 |

The deep dives' generated tables use [compatibility data](../config/compatibility.yaml),
the [lab catalog](../config/lab-catalog.yaml) and each notebook's heading.
The folder timings below come from the built modules in that catalog.

---

## 5. The three development paths

Choose where the agent loop runs. Microsoft Agent Framework can orchestrate
these workflows; [notebooks 45-48](../13-agent-framework-and-workflows/README.md)
show how to add middleware, checkpoints and human decisions.

| Path | What it is | Choose it when | Labs |
| --- | --- | --- | --- |
| **Anthropic Messages API** | `POST /anthropic/v1/messages` using the Anthropic SDK pointed at Foundry. Same SDK as the direct Claude API, different base URL and auth. | You are porting existing Claude code, or you want the widest Claude API surface. | notebooks 01-29 |
| **Claude Agent SDK** | The local Claude Code harness uses native Foundry mode (`CLAUDE_CODE_USE_FOUNDRY=1`) and Entra ID. | You want a local loop with permissions, hooks and sessions. | notebooks 30-33 |
| **Foundry Agent Service** | The project endpoint manages registered agents and hosted runtimes. | You need project-level management or a managed container. | notebooks 34-36, 49-52 |

For the Agent SDK, use exactly one inference locator: `ANTHROPIC_FOUNDRY_RESOURCE`
or `ANTHROPIC_FOUNDRY_BASE_URL`. For project agents, start with `/agents`.
In the [historical notebook 34 run](../WORKSHOP-VALIDATION-REPORT.md#what-to-expect-in-the-room),
legacy `/assistants` accepted creation but failed at runtime with
`invalid_deployment`. The GPT comparison was a recorded reference.

---

## 6. How to work through it

### Step 0 - now

Pick a route on the [challenge page](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/).
It lists the labs, evidence and person responsible for the next action.
Without Azure, stop after the board discussion and revisit live work later.

### Step 1 - environment

Allow about 30 minutes for [00 setup and preflight](../00-setup/README.md).
Select the workshop `.venv` as your VS Code notebook kernel. For live labs,
resolve preflight failures first. Standard preflight contacts Azure and makes
a model call. Check for separate prerequisites such as the [governance
environment](../governance/README.md) for the ACS step of notebook 57.

### Step 2 - the core capabilities

Notebooks 01 to 29 cover the foundations. Start with the hosting probe and
first call, or choose the topics your team needs.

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

Compare the local harness (folder 08) with project agents (09). Folders
10 to 18 extend the workshop through governance, operations and the capstone.
Open a folder for its prerequisites. Times are teaching estimates, not evidence
of execution. Check the [rehearsal record](delivery/customer-rehearsal.md) before choosing live labs.

<!-- BEGIN GENERATED: folder-times-agents -->
| Folder | Notebooks | What you get |
| --- | --- | --- |
| [`08-claude-agent-sdk/`](../08-claude-agent-sdk/README.md) | 30 to 33 (4 notebooks, 125 min) | A least-privilege agent with a bounded working directory, reviewing a credit memo. |
| [`09-foundry-agent-service/`](../09-foundry-agent-service/README.md) | 34 to 36 (3 notebooks, 100 min) | Claude agents registered in a Foundry project, grounded on Azure AI Search over MCP, and your own runtime deployed as a hosted agent. |
| [`10-claude-advanced/`](../10-claude-advanced/README.md) | 37 (1 notebook, 45 min) | S04: Credit memo and covenant monitoring. |
| [`11-tools-mcp-and-skills/`](../11-tools-mcp-and-skills/README.md) | 38 to 40 (3 notebooks, 150 min) | S16/S05/S04/S06: Versioned toolboxes, skills and read-only banking MCP. |
| [`12-knowledge-and-iq/`](../12-knowledge-and-iq/README.md) | 41 to 44 (4 notebooks, 210 min) | S09/S03/S02/S10: Permission-aware policy retrieval, loan intake and regulatory change. |
| [`13-agent-framework-and-workflows/`](../13-agent-framework-and-workflows/README.md) | 45 to 48 (4 notebooks, 255 min) | S09/S06/S13/S02: Agent Framework on Claude, AML-to-SAR workflow, harness research assistant and A2A KYC orchestration. |
| [`14-hosted-and-voice-agents/`](../14-hosted-and-voice-agents/README.md) | 49 to 52 (4 notebooks, 225 min) | S05/S14/S16/S06/S08/S07: Fraud, surveillance, payment sweeps and contact-centre escalation. |
| [`15-evaluate-observe-improve/`](../15-evaluate-observe-improve/README.md) | 53 to 56 (4 notebooks, 225 min) | S20/S01/S19: Model-risk evidence, complaints and suitability review. |
| [`16-secure-and-govern/`](../16-secure-and-govern/README.md) | 57 to 59 (3 notebooks, 130 min) | S16/S20: Payment maker-checker and governed agent estate. |
| [`17-operate-and-cost/`](../17-operate-and-cost/README.md) | 60 to 61 (2 notebooks, 90 min) | S20/S08: Cost per case and resilient contact-centre operations. |
| [`18-capstone/`](../18-capstone/README.md) | 62 (1 notebook, 90 min) | S01-S20: Tidewater Provisions from onboarding to the examiner evidence pack and a board export. |
<!-- END GENERATED: folder-times-agents -->

For [notebooks 35 and 36](../09-foundry-agent-service/README.md), the
facilitator prepares the dedicated Search toolbox and hosted containers in
advance. Notebook 36 invokes those containers by default.

### Step 4 - review the evidence and hand it over

For the payment case, compare the challenge's release denial with the
[Lab 57 receipt](../16-secure-and-govern/README.md). Check which policy engine
ran. Keep the [Lab 62 examiner pack](../18-capstone/README.md) local; merge
its separate `board-import.json` into the same board as the challenge. Review
**TLS-002** and the [report](https://dhangerkapil.github.io/foundry-claude-workshop/report/?workshop=challenge-a1)
with the sponsor in the same browser. Export the board to keep your decisions;
sharing its URL does not transfer your entries.
Finish with the [cleanup inventory](delivery/cleanup.md) across all selected labs.

### Delivery formats

- **Facilitated:** use the [facilitator guide](facilitator/README.md) to select a subset and check capacity.
- **Self-paced:** choose a topic from the [learning path](../README.md#learning-path).
- **Take-home:** continue with the [take-home track](take-home.md).

---

## 7. Current scope boundaries

The workshop does not cover computer use, Claude Managed Agents, fine-tuning,
reserved throughput or sovereign clouds. Check the [matrix](compatibility.md)
before drawing conclusions about support. **Not documented** and **not
supported** mean different things.

The [24 December 2026 rehearsal notes](delivery/customer-rehearsal.md)
identify narrower limits within the published labs. For example, 44 uses a
local Web IQ fixture, 48 uses in-memory A2A transport, and 59 checks gateway
policies locally. Direct calls in 60 do not establish router availability.

---

## 8. Why this is a living document

Hosting support and limits change. Check each [matrix](compatibility.md) row's
source, verification method and review date before relying on it. For a
correction, update the source data and regenerate the affected sections
rather than changing generated tables by hand. See [Contributing](../CONTRIBUTING.md).

---

## Next

- Building something specific: read the deep dives in section 4.
- Ready to set up: [`00-setup/`](../00-setup/README.md).
- Just want the facts table: [the compatibility matrix](compatibility.md).
