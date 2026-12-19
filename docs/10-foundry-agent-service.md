# 10 - Foundry Agent Service

**Labs:** [34 - Claude agents in Foundry Agent Service](../09-foundry-agent-service/README.md),
[35 - Toolbox and Skills](../09-foundry-agent-service/README.md),
[36 - Hosted agents](../09-foundry-agent-service/README.md)
[49-52 - Hosted, routines, memory and voice](../14-hosted-and-voice-agents/README.md)
**Read first:** [09 - The Claude Agent SDK](09-agent-sdk.md)

This is the one area where **Hosted on Azure is better than Hosted on Anthropic**, because
Foundry Agent Service has no Anthropic-hosted equivalent. It is Foundry's own agent runtime -
agents as first-class project resources, with managed tools, a shared toolbox over MCP, and the
option to deploy your own container as a managed agent.

It is also the area where the documentation is furthest behind reality, so most of what follows
comes from **live probes rather than published pages**.

---

## Verified Claude support on the v1 `/agents` surface

Claude is absent from the Learn model enumeration for prompt agents. Reading only the
documentation, you would conclude Claude agents are not supported.

**Historical evidence (2026-12-15 record of the earlier-model baseline):** the
recorded probe created and ran Claude prompt agents on the v1 `/agents` surface
against a `claude-sonnet-5` deployment. **Function calling, code interpreter and web search all
executed.** Six workshop agents created by notebook 34 across repeated probe runs were still
resolvable at re-verification - a single clean run of the notebook registers four.

Re-probed on 2026-12-15 with Claude Haiku 5.5 prompt agents
([`probes/2026-12-15-prompt-agent-tools.md`](probes/2026-12-15-prompt-agent-tools.md)): function
calling, code interpreter, web search, toolbox MCP and A2A tools all worked. The memory-search
tool was never called by Haiku 5.5 (two runs) or Sonnet 5.5 (one run), so treat Foundry memory
with Claude prompt agents as unproven. Guardrails (deployment-time content filtering) don't
cover Claude deployments; a hosted agent's preview `rai_config` does apply to its traffic
(notebook 36, [`probes/2026-12-15-hosted-rai-config.md`](probes/2026-12-15-hosted-rai-config.md)).

The absence of Claude from the model list is a documentation gap, not a platform limit - and it
is itself one of the Foundry gaps this workshop reports. This row was previously marked
pessimistically on documentation evidence alone; the probe corrected it. That is the compatibility
process working, and it is worth noticing which direction the correction went.

### Legacy `/assistants` incompatibility

There are **two agent surfaces**, and the distinction is the teaching point of notebook 34.

The legacy `/assistants` surface **accepts a create call with a Claude deployment** and then
fails the **run** with `invalid_deployment`. The failure is late, and the error arrives after
you have already built a working-looking agent.

Historical probe (2026-09-01): an identical GPT-4o control run on the same
surface succeeded, isolating the cause to the model rather than the request.
It is retained as known issue `assistants-api-rejects-claude`.

Reviewers accepted notebook 34 on 17 December 2026. The legacy Claude run
returned `invalid_deployment` as expected. Four Sonnet 5.5 runs completed on
the current agent surface. The GPT comparison used a recorded reference.

**Use the v1 `/agents` surface. The legacy `/assistants` surface is incompatible with Claude runs.**

### SDK 2.12 code examples

```python
from fsi_workshop.foundry_agents import create_prompt_agent, project_client, run_agent

# GA operations use the default client; no blanket preview opt-in.
with project_client() as project:
    version = create_prompt_agent(
        "triage-example",  # registered as fsiws-triage-example
        model_role="sonnet",
        instructions="Triage synthetic fraud evidence. Draft advice for a human reviewer.",
        client=project,
    )
    # The helper reuses unchanged content; otherwise it calls agents.create_version.
    # It pins the agent endpoint to that version with agents.update_details.
    result = run_agent("triage-example", "Explain card testing in one sentence.", client=project)
    print(result.summary(), result.text)
```

```python
# The underlying invocation is the same for prompt and hosted agents:
# create_version -> update_details(agent_endpoint=...) -> agent-bound Responses.
# activate_agent builds the endpoint selector with this version at 100% traffic.
from fsi_workshop.foundry_agents import activate_agent

with project_client() as project:
    activate_agent("triage-example", str(version.version), client=project)
    with project.get_openai_client(agent_name=version.name) as responses:
        response = responses.responses.create(input="Explain card testing in one sentence.")
    # No extra_body={"agent_reference": ...} on the project-wide client.
```

```python
from azure.ai.projects.models import ToolboxSkillReference
from fsi_workshop.foundry_agents import create_skill, create_toolbox

# .skills is GA in SDK 2.12. Learn still labels the service preview and some
# examples still use the removed .beta.skills group: do not copy that path.
# Creation is synchronous; SkillVersion has no provisioning-state field.
with project_client() as project:
    skill = create_skill(
        "fsiws-triage-example",
        description="Review synthetic fraud evidence in a fixed order.",
        instructions="Record facts, identify missing evidence, then draft a recommendation.",
        client=project,
    )
    toolbox = create_toolbox(
        "fsiws-triage-example",
        tools=[],
        skills=[ToolboxSkillReference(name=skill.name, version=str(skill.version))],
        client=project,
    )
    # create_toolbox creates/reuses a version, then explicitly calls
    # project.toolboxes.update(name, default_version=str(toolbox.version)).
    # Set make_default=False to stage a version without changing the default.
```

```python
from fsi_workshop.foundry_agents import toolbox_mcp_tool

# Persist only an already configured Entra-authenticated project connection.
# FSI_TOOLBOX_MCP_CONNECTION takes its name; provisioning resolves the ID below.
connection_tool = toolbox_mcp_tool(
    "fsiws-triage-example", project_connection_id="<toolbox-connection-id>"
)

# Agent-bound Responses calls reject request-time tools overrides (HTTP 400).
# create_prompt_agent also rejects stored bearer tokens. A connection is required.
with project_client() as project:
    create_prompt_agent(
        "triage-toolbox-example",
        instructions="Read the synthetic triage procedure before drafting advice.",
        tools=[connection_tool], client=project,
    )
    result = run_agent(
        "triage-toolbox-example", "Read the triage procedure before advising.",
        client=project,
    )

# Skill uploads additionally require storage network access from the project
# and its managed identity's Storage Blob Data Contributor role. A failed upload
# can leave a Creating skill with no versions. create_skill raises an actionable
# SkillProvisioningError; provisioning stops without substituting another skill.
# Inspect the stuck resource before retrying; cleanup remains a facilitator step.
```

---

## Toolbox over MCP

Toolboxes are created and managed in Foundry, but they are not limited to Foundry agents:

> Any MCP-compatible runtime or client can use a toolbox.

The consumer endpoint is
`{project_endpoint}/toolboxes/{name}/mcp?api-version=v1`, over streamable-HTTP MCP, with an Entra
bearer token at scope `https://ai.azure.com/.default`.

**Nothing in that contract is model-specific.** So a Claude-backed agent reaches Toolbox directly,
without depending on the Responses path. That is a genuinely useful architectural fact: shared,
governed, centrally managed tools, consumed by a runtime you control.

Two caveats found by probing, both worth knowing before you design around it:

**The endpoint does not block `tools/call` when a tool sets `require_approval=always`.** Approval
enforcement is entirely the agent runtime's responsibility. Reading `require_approval` and
assuming the platform enforces it gives you an approval gate that is not there. For regulated workloads this is
an important human-in-the-loop enforcement boundary. Notebook 24
builds the application-layer approval pattern; notebook 35 focuses on Toolbox authentication
and grounding and does not claim that Toolbox enforces approval.

**`prompts/list` returns 500.** Pass `load_prompts=False`.

One further caveat from notebook 35: `tool_search` can end a run unexpectedly - known issue
`toolbox-tool-search-ends-run`.

---

## Hosted agents: bring your own runtime

You can deploy your own container into a Foundry project and invoke it over the Responses
protocol, with a managed identity. The facilitator script deploys two for notebook 36 to invoke:
one running a raw Anthropic Messages API loop, one running the Claude Agent SDK.

This is where "Claude Agent SDK" and "Foundry-managed agent" stop being alternatives and become
the same deployment.

**Verified deployment shape:** `create_version_from_code` with `remote_build`, runtime
`python_3_13`, cpu `1` / memory `2Gi`. Roughly 5 to 12 minutes per deploy. The 240 MB
`claude-agent-sdk` payload did not break remote build.

### Four deployment failure modes

These were all found by probing, and each one costs an hour if you meet it cold.

**The sample's default model does not exist on Azure hosting.** The official sample's
`azure.yaml` in the audited revision pinned `ANTHROPIC_MODEL` to an older
Hosted-on-Anthropic-only model. The dated compatibility record preserves that
sample defect and its exact model name.
Override it with your deployment name. This is the same class of defect as
`claude-code-default-deployments` in [Models and hosting](01-models-and-hosting.md).

**The runtime identity needs an account-scope role, not a project-scope one.** Foundry User or
Cognitive Services User on **the account behind the project endpoint**. Deploying with
project-scope permissions succeeds, reports `active`, and then returns a bare **500 on invoke**
minutes later. And because a resource group often contains several Cognitive Services accounts,
`az cognitiveservices account list --query "[0].id"` silently picks the wrong one. Match the
account name to the host in your project endpoint. RBAC propagation takes 2 to 5 minutes.

**Project skills are discovered only at `<cwd>/.claude/skills/<name>/SKILL.md`.** A plain
`skills/` directory is not scanned, even with `setting_sources=["project"]`. This fails
**silently**: tools work, every skill call returns "Unknown skill", and the model answers from
general knowledge instead. The output looks fine. (The discovery paths were string-extracted from
the bundled binary to confirm this.)

**Tool results arrive as `UserMessage`.** So a skill invocation returns the whole `SKILL.md` body
on the message stream. Concatenating every text block echoes the entire procedure into the reply -
which **passes a format check while being unusable**. Filter to `AssistantMessage`, or read
`ResultMessage.result`.

Note that three of those four failures are silent or misleading rather than loud. That is the
character of this area, and it is why notebook 36 is gated.

### Deployment contract details

- The zip carries `main.py` and `requirements.txt` **at the root**, with no manifest inside.
- Maximum 250 MB.
- cpu/memory are **Kubernetes-style pairs** (`"0.5"`/`"1Gi"`, `"1"`/`"2Gi"`, `"2"`/`"4Gi"`), not
  the `ContainerMemoryLimit` enum used by Code Interpreter.
- The uploaded stream **must expose a `.name` ending in `.zip`** or the service rejects it with
  "Code part filename must end with .zip". The helper uses a named `BytesIO` subclass.
- The build-state field is **`status`, not `provisioning_state`**, and it is an enum. `str()`
  yields `"AgentVersionStatus.ACTIVE"`, so read `.value`. Either mistake produces an identical
  false hang on a build that has already finished.
- Unlike toolboxes, a new hosted agent gets a default traffic rule of `@latest` at 100%, so no
  promotion step is needed. Version selection is **not consistent across resource types** in this
  API.
- SDK 2.12 base hosted deployment uses the GA client. Optional RAI attachment and egress credential rules require `allow_preview=True`.
- Logs come from `agents.get_session_log_stream(agent_name, version, session_id)`, which is a
  **live blocking stream** - run it in a separate process from the invoke.

```python
from pathlib import Path
from azure.ai.projects.models import EgressPolicy, RaiConfig
from fsi_workshop.foundry_agents import deploy_hosted_agent, wait_for_hosted_agent

# Optional preview configuration. This attaches an EXISTING policy; it does not
# create one or prove Claude filtering. EgressPolicy accepts credential_rules
# using the SDK's EntraCredentialRule/CredentialDestination/CredentialMatch models.
# An empty credential_rules list retains existing behavior, not deny-all egress.
rai = RaiConfig(rai_policy_name="<existing-policy-name>")
egress = EgressPolicy(credential_rules=[])  # replace with reviewed credential rules

with project_client(allow_preview=True) as project:
    hosted = deploy_hosted_agent(
        "hosted-analyst",
        Path("src/hosted_agents/fsi-claude-hosted"),
        runtime="python_3_13",  # CodeConfiguration dependency_resolution=remote_build
        rai_config=rai, egress_policy=egress, client=project,
    )
    # HostedAgentDefinition advertises ProtocolVersionRecord("responses", "2.0.0")
    # using keyword arguments. An unchanged source/config reuses its version.
    wait_for_hosted_agent("hosted-analyst", str(hosted.version), client=project)
    activate_agent("hosted-analyst", str(hosted.version), client=project)

# Omit both optional policy arguments and use project_client() for the GA path.
# RAI/egress wiring has offline payload tests; enforcement is not live-verified by T7.
```

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**19 tracked capabilities in this area.**

On Hosted on Azure: 6 native, 6 partial, 2 preview, 1 custom work, 1 conflicting sources, 2 not documented, 1 missing.

3 of these behave differently depending on hosting type: `foundry-expanded-messages-responses`, `foundry-prompt-agents-claude`, `foundry-responses-api-claude`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `foundry-agent-resiliency` | Custom work | Custom work | extension<br>(self-paced extension) | GA long-running resiliency; Claude case-agent resume across redeployment remains untested. |
| `foundry-autopilot-agents` | Preview | Preview | demo<br>(shown, not run by learners) | Frontier preview; autonomous-agent tenant access required. Claude applicability inferred; facilitator demo only. |
| `foundry-coding-agent-skill` | Native | Native | demo<br>(shown, not run by learners) | GA Microsoft Foundry skill in the Dev Pack; Claude Code is a documented host. Facilitator setup demo. |
| `foundry-copilot-harness` | Not documented | Not documented | demo<br>(shown, not run by learners) | Microsoft Copilot harness preview; Claude compatibility unknown. Facilitator tenant demo only. |
| `foundry-developer-tooling` | Partial | Partial | core<br>(taught in the main path) | Dev Pack, azd ai agent and Foundry Toolkit GA; Foundry MCP Server preview. Setup surface, not an extra executed notebook. |
| `foundry-expanded-messages-responses` | Partial | Not documented | core<br>(taught in the main path) | Expanded API support is an announcement, not universal Claude Responses parity. Current agents and legacy assistants still differ; T9 re-probe required. |
| `foundry-hosted-agent-claude-agent-sdk` | Native | Native | gated<br>(has a prerequisite or caveat) | works; four separate silent failure modes on the way there |
| `foundry-hosted-agent-code-deployment` | Native | Native | core<br>(taught in the main path) | GA hosted code deployment, azd ai agent and registry/Toolkit routes. The agent runtime is in Foundry; the called Claude deployment independently chooses model hosting. The recorded live probe used Azure-hosted Claude only. |
| `foundry-hosted-agent-egress` | Partial | Partial | core<br>(taught in the main path) | Base egress controls GA; transform rules, secret headers and Azure Policy governance preview. Claude wiring inferred; prove Audit then Enforced behavior. |
| `foundry-memory-snapshots` | Preview | Preview | demo<br>(shown, not run by learners) | Preview runtime snapshots; pre-loaded corpus demo only, distinct from the Memory Store service. |
| `foundry-memory-stores` | Missing | Missing | extension<br>(self-paced extension) | Preview service requires Azure OpenAI chat and embedding deployments; demonstrate as a GPT control beside Claude, with retention TTL. The memory-search tool gave Claude Haiku 5.5 and Sonnet 5.5 prompt agents no search call (probed, 3 runs; Opus 5.5 not probed). |
| `foundry-prompt-agents-claude` | Native | Not documented | core<br>(taught in the main path) | **Azure:** confirmed live with function calling, code interpreter, web search, toolbox MCP and A2A tools; the memory-search tool was never called by Haiku 5.5 (2 runs) or Sonnet 5.5 (1 run) on 2026-12-15 **Anthropic:** no Anthropic-infrastructure deployment was available to probe |
| `foundry-publish-m365-agent365` | Partial | Partial | demo<br>(shown, not run by learners) | Microsoft365/Teams publication and Agent365 have mixed GA/preview surfaces. Claude applicability inferred; facilitator tenant only. |
| `foundry-responses-api-claude` | Partial | Not documented | core<br>(taught in the main path) | **Azure:** the v1 /agents surface accepts Claude; the legacy /assistants surface rejects it **Anthropic:** no Anthropic-infrastructure deployment was available to probe |
| `foundry-routines` | Conflicting sources | Conflicting sources | core<br>(taught in the main path) | Learn GA versus SDK docstring preview. Schedule, timer, GitHub and Teams triggers; runtime approval must precede payment actions. |
| `foundry-toolbox-over-mcp` | Native | Native | core<br>(taught in the main path) | GA versioned MCP endpoint; promote the default_version explicitly with toolboxes.update. Runtime approval is still a separate control. Notebook 38 passed on 2026-12-17 using the signed interpreter result. |
| `foundry-voice-cascaded-claude` | Native | Native | extension<br>(self-paced extension) | GA self-deployed cascaded voice path explicitly supports Anthropic Claude in Foundry. Managed realtime voice is a separate model path. |
| `langgraph-foundry-hosting` | Partial | Partial | extension<br>(self-paced extension) | AzureAIAnthropicChatModel is documented; hosted LangGraph credit-memo adaptation is an extension, not a validated notebook. |
| `playwright-workspaces-browser-automation` | Not documented | Not documented | demo<br>(shown, not run by learners) | Remote Playwright MCP and browser automation have mixed maturity. Claude MCP integration inferred; Foundry BrowserAutomationTool support unknown. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

Three labs, three shapes of the same fraud and surveillance problem:

**Notebook 34 - card fraud triage desk.** Four Claude agents registered in the project, plus a live
reproduction of the `/assistants` failure with a GPT control. The lesson is as much about
diagnosis as about agents: when a platform fails on one model and not another, the control run is
what tells you which.

**Notebook 35 - grounded fraud pattern lookup.** Claude calls a dedicated Toolbox
over MCP. Azure AI Search uses a simple text query over four synthetic pattern
definitions. This lookup needs no embedding deployment. Learners inspect the
skills attached to the served version, which can be empty when skill package
storage is unavailable.

**Notebook 36 - surveillance analyst assistant on a managed identity.** Two containers deployed into
the project, both serving Agent Skills, invoked over the Responses protocol. The deployed agent
produces a skill-formatted surveillance decision: structuring identified at 96 to 99% of the
10,000 EUR threshold within 72 hours, escalated to the MLRO.

That output is the point. A surveillance decision that a compliance officer can act on has to
follow a defined procedure, and Agent Skills are how the procedure is encoded and kept out of the
prompt. Notebook 36 is gated at 55 minutes and needs additional RBAC - read its README first.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Claude agents in Foundry Agent Service** - 30 min, 1 notebook(s). Example scenario: Card fraud triage desk.

| Notebook | What it covers |
| --- | --- |
| [`34-claude-agents-in-foundry.ipynb`](../09-foundry-agent-service/34-claude-agents-in-foundry.ipynb) | Claude agents in Foundry Agent Service |

**Toolbox and Skills for Claude agents** - 30 min, 1 notebook(s). Example scenario: Grounded fraud pattern lookup.

| Notebook | What it covers |
| --- | --- |
| [`35-toolbox-and-skills.ipynb`](../09-foundry-agent-service/35-toolbox-and-skills.ipynb) | Toolbox and Skills for Claude agents |

**Hosted agents - bring your own Claude runtime** - 40 min, 1 notebook(s). Example scenario: Surveillance analyst assistant on a managed identity.

| Notebook | What it covers |
| --- | --- |
| [`36-hosted-claude-agent.ipynb`](../09-foundry-agent-service/36-hosted-claude-agent.ipynb) | Hosted agents: bring your own Claude runtime |

**Hardened hosted Claude agent** - 60 min, 1 notebook(s). Example scenario: S05/S14: Fraud triage and trade surveillance.

| Notebook | What it covers |
| --- | --- |
| [`49-hardened-hosted-claude.ipynb`](../14-hosted-and-voice-agents/49-hardened-hosted-claude.ipynb) | Harden a hosted Claude payment reviewer |

**Routines with human approval** - 45 min, 1 notebook(s). Example scenario: S16: Scheduled payment-exception sweep.

| Notebook | What it covers |
| --- | --- |
| [`50-routines-human-approval.ipynb`](../14-hosted-and-voice-agents/50-routines-human-approval.ipynb) | Schedule a payment-exception sweep for human review |

**Resilient case agent with a durable file and memory** - 60 min, 1 notebook(s). Example scenario: S06: Long-running AML case investigation.

| Notebook | What it covers |
| --- | --- |
| [`51-resilient-case-agent.ipynb`](../14-hosted-and-voice-agents/51-resilient-case-agent.ipynb) | Resume a durable AML case with qualified memory |

**Cascaded Claude voice agent** - 60 min, 1 notebook(s). Example scenario: S08/S07: Lost-card hotline and sanctions-wire escalation.

| Notebook | What it covers |
| --- | --- |
| [`52-cascaded-claude-voice.ipynb`](../14-hosted-and-voice-agents/52-cascaded-claude-voice.ipynb) | Cascaded Claude voice with host-enforced step-up |

**Total: 7 notebook(s), about 325 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Claude agents in Foundry Agent Service

#### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `sonnet` (resolves to `claude-sonnet-5-5` in the reference environment) |
| Deployments | `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-opus-5-5`, each at the default 40 RPM / 40,000 ITPM / 8,000 OTPM (subscription-wide per model and version) |
| Authentication | Entra token via `DefaultAzureCredential` |
| API-key fallback | None. The reference Foundry resource has `disableLocalAuth: true` |
| Measured cost | Not captured in the executed notebook |
| Measured tokens | Captured per run in the executed notebook - read the token counts printed by its final cell |
| Cost ceiling | No numeric lab-level ceiling was captured in the executed notebook |

Do not invent a token or dollar budget for this lab. Agent Service runs bill model tokens like
other model calls, and server-side tools may add their own charges. In particular,
[Code Interpreter](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/code-interpreter)
has an additional session charge; Microsoft documents a one-hour active session with a
30-minute idle timeout, and concurrent conversations create separate sessions. The executed
notebook captured token counts, not billing totals.

#### Data classification

Synthetic throughout. The prompts describe card-testing fraud patterns, transaction IDs and analyst roles, but they are workshop examples. Do not paste real cardholder data, PANs, fraud case notes, merchant investigation material or customer records into the shared workshop project.

The lab deliberately leaves agents in the project. That is useful for audit inspection, but it also means prompt text, tool definitions and descriptions are visible to project members. Keep all lab content synthetic.

#### Minimum live path and safe stop point

If time is short, run the legacy assistants probe and the versioned prompt-agent run. Those two cells teach the core point: the legacy assistants API cannot run Claude, while the versioned agents API can.

Safe stop point is after the fraud analyst agent returns `status=completed`. The server-side tools are valuable, but they can be assigned as take-home work if the room already understands the distinction between the two agent APIs.

If Sonnet quota is exhausted, use Haiku 5.5 (role `small`) for the agent runs, or Opus 5.5 only if the facilitator has budgeted for it. All three default to 40 RPM / 40,000 ITPM / 8,000 OTPM.

#### Knowledge check

1. Which API accepted a Claude-backed assistant and then failed every run?
2. What was the error code from the failed Claude assistant run?
3. Which API path created and ran a Claude agent successfully?
4. Why is the GPT control important evidence?
5. Which tool type returns a call that your application must fulfil rather than executing the business function in Foundry?

Answer to 2: `invalid_deployment`.

#### Stretch challenge

Add a second synthetic prompt agent that uses `model_role="opus"` and asks for a short fraud-policy critique. Keep the prompt synthetic, record the output types and token counts, then compare it with the Sonnet run without claiming one model is better from a single sample.

REJECTED: switching the whole lab to Opus by default, because the verified Sonnet deployment is the intended core path and Opus has different quota and pricing characteristics.

#### Accessibility notes

- The main evidence is printed as text: `create_status`, `run_status`, `run_error_code`, output types and token counts.
- The architecture diagram is a summary. The numbered steps and expected output carry the same information in text.
- When presenting, read the Claude and GPT rows aloud before explaining the conclusion.
- Do not rely on colour in the Foundry portal. Name the agent and version shown on screen.

### Toolbox and Skills

#### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `sonnet` (resolves to `claude-sonnet-5-5` in the reference environment) |
| Deployments | `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-opus-5-5`, each at the default 40 RPM / 40,000 ITPM / 8,000 OTPM (subscription-wide per model and version) |
| Authentication | Workshop Entra credential chain and a `UserEntraToken` RemoteTool connection. Read access to ARM connection properties is required to verify the audience. |
| API-key fallback | None. The reference Foundry resource has `disableLocalAuth: true` |
| Required provisioning | The [facilitator run sheet](facilitator/run-sheets/35-toolbox-and-skills.md) describes the dedicated toolbox, index and two connections. Section 3 creates or reuses the prompt agent. |
| Usage | Read the token counts in the grounded run summary. Setup checks alone provide no model usage evidence. |
| Limits | `run_agent` caps output tokens and tool calls. The lab has no fixed dollar ceiling. |

#### Data classification

Synthetic and workshop-scoped. The Azure AI Search index contains synthetic fraud-pattern reference content. Do not point the workshop toolbox at real case notes, customer records, suspicious-activity material or non-public fraud investigations in a shared project.

The agent stores the connection ID (`project_connection_id`). Set `FSI_TOOLBOX_MCP_CONNECTION=fsiws-nb35-fraud-user-mcp` before starting the lab. Keep tokens out of the agent definition.

#### Minimum live path and safe stop point

Run the first three code cells in order to check the endpoint, served Search tool
and connection. Stop here for a demonstration without inference. For the live
path, continue through the output-type check. Require a successful run,
`mcp_list_tools`, at least one error-free `mcp_call` and an answer that matches
the retrieved card-testing indicators.

If the Toolbox call returns 401 or 403, check the connection, not the agent: confirm `FSI_TOOLBOX_MCP_CONNECTION` names an Entra-authenticated connection and that its identity can reach the toolbox. Do not paste a token into the agent definition and do not add API-key auth; the reference resource has no API-key fallback.

#### Knowledge check

1. Why can a client outside Foundry use a Foundry Toolbox?
2. What exact query-string suffix is required on the MCP URL?
3. Which auth property does the lab use for the Toolbox, and why not a stored token?
4. Why is `headers` rejected?
5. Why does a skill not appear in `tools/list`?
6. What happens when `toolbox_search` finds zero matching tools in the measured lab?

Answer to 3: `project_connection_id`, referencing an Entra-authenticated project connection. A raw token in `authorization` would expire in about an hour and expose a credential to every reader of the agent definition; `create_prompt_agent()` refuses it, and the agent endpoint rejects run-time `tools` overrides.

#### Stretch challenge

Add a second Azure AI Search-backed tool to the toolbox, create a new toolbox version, and deliberately leave it unpromoted. Confirm that consumers still see the old default. Then promote the new version with `toolboxes.update(name, default_version=...)` and re-run the agent.

REJECTED: adding `toolbox_search` as the stretch path for this small toolbox, because the measured zero-result behaviour turns an ordinary miss into a failed run.

#### Accessibility notes

- The important evidence is printed as text: URL suffix, default version, output types, token counts and skill names.
- The architecture diagram is a summary. The step list and expected output provide the same information in text.
- When presenting, read the `mcp_list_tools` and `mcp_call` counts aloud.
- Do not rely on colour or portal icons to distinguish tools from skills. State that tools are callable and skills are resources.

### Hosted agents

#### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `sonnet` (resolves to `claude-sonnet-5-5` in the reference environment) |
| Deployments | `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-opus-5-5`, each at the default 40 RPM / 40,000 ITPM / 8,000 OTPM (subscription-wide per model and version) |
| Container size | `cpu="1"`, `memory="2Gi"` |
| Runtime | `python_3_13` |
| Deploy time, measured | 5 to 12 minutes per version, dominated by `remote_build` |
| Notebook execution, measured | 307.5 seconds on 2026-08-31, including two cold starts |
| Extra Azure permission needed | Ability to create a role assignment on the AI account |

**This lab adds an active-session compute meter.** Managed hosting bills CPU and memory while
a hosted-agent session is active, including the warm window after a request. The idle timeout
is configurable from 5 to 60 minutes and defaults to 15. When it elapses, Foundry deprovisions
the compute and Microsoft documents no cost while the agent is not serving requests.

The exact active-session rate has **not** been measured and is deliberately not quoted here.
Do not quote a number to a customer that you have not verified against Microsoft pricing for
their region and CPU/memory shape. A prompt agent does not use this managed-container meter,
though model and tool usage still incurs its normal charges.

#### Data classification

Synthetic throughout. The customer records, KYC dates, PEP flags and transactions are workshop fixtures written into `main.py`.

They are shaped like real surveillance data on purpose, because that is what makes the structuring pattern recognisable. That shape is also exactly why you must not swap in real data: this container is deployed into a shared Foundry project, its logs are readable by anyone with project access, and the session log stream shows request content.

#### Minimum live path and safe stop point

If time is short, deploy nothing live. Walk through sections 1 to 4 of the notebook against agents deployed before the session, then show section 8's failure-mode list. The deployment itself is 5 to 12 minutes of waiting and teaches less than the failure modes do.

Safe stop point is after section 7, once both surveillance queries have run and the credit query has been shown not to inherit the surveillance format.

This lab is an extension for a reason. It needs an extra Azure permission (creating a role
assignment), adds active-session CPU and memory charges, and leaves persistent agent versions
and session state. Do not put it in a core track without checking that delegates can actually
create role assignments in the target subscription.

#### Knowledge check

1. A prompt agent and a hosted agent both run Claude. What actually moves between them?
2. Your agent deployed with `status: active` and every invoke returns 500. What are the two things to check first?
3. Where must project skills live for the Claude Agent SDK to find them?
4. Why does the smoke test assert on output format rather than on HTTP 200?
5. Which lab path adds an active-session compute meter, and when does that meter stop?
6. Why is `dontAsk` an acceptable permission mode for this container?

Answer to 2: whether the container crashed for a missing dependency (`azure.identity.aio` needs `aiohttp`, which `azure-identity` does not declare), and whether the agent's identity has a data-plane role on the correct account. Neither cause appears in the 500.

#### Stretch challenge

Add a third skill - a sanctions-screening escalation procedure - and route to it with a customer who has `sanctions_match: True`. Then verify two things: that the new skill fires for the sanctions case, and that it does **not** leak its format into the surveillance case. Cross-contamination between skills is the failure mode that matters, and it only shows up when you have more than two.

REJECTED: adding a skill that instructs the model to file a report or freeze an account, because a customer-impacting action behind a procedure file is exactly the control failure notebooks 22-25 exist to prevent.

#### Accessibility notes

- Every result is printed as text: `status`, `identity`, marker counts, `DECISION:` and `GAPS:`.
- The pass criterion is a printed count (`6/6`), not a colour or an icon.
- Deploy progress is announced in words before the wait, so a long silence is expected rather than alarming.
- When presenting, say the marker names and the version numbers aloud. Do not say "the highlighted line".
- Build waits are minutes long. Say so before starting, so screen-reader users know the session is still active.

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with source
URLs, probe evidence and verification dates. Rows in this area carry `live_evidence` from probes
against a real project - see the "What we actually observed" section of
[the compatibility matrix](compatibility.md).

Known issues referenced here: `assistants-api-rejects-claude`, `toolbox-tool-search-ends-run`.
See the [compatibility matrix](compatibility.md), whose
`known_issue` qualifiers carry the current status of each gap.

## Hardened hosting, routines, memory and voice (49-52)

Reviewers accepted the hosted and memory exercises (49 and 51) on
17 December 2026. Enforced egress blocked Application Insights in 49.
A reviewer checked eight stored Foundry responses before cleanup. On
18 December, service logs confirmed the original manual dispatch usage in
50. The dispatch reached its 800-token limit and the body remained unreadable
(HTTP 403). The new run of 52 captured response IDs and speech meters. It
remains on hold because the service did not report Claude usage. See the [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
and the [hosted and voice guide](../14-hosted-and-voice-agents/README.md).

The hosted PoC uses a dedicated runtime, a pinned toolbox version and an
application policy gate. Only that gate can produce a synthetic business-write
receipt. It requires distinct host-held maker/checker identities and a USD 10,000
maximum. Toolbox approval metadata alone is insufficient; see
`foundry-toolbox-approval-not-enforced`. Guardrail and egress tests use newly
created, version-scoped resources. They must preserve existing policy state and
check the earlier hosted lab after enforcement. A dangling guardrail reference
must be distinguished from the application's independent fail-closed gate.

The routine prepares D07 payment-exception drafts at 08:00 UTC. Its teaching run
registers a disabled schedule, performs one bounded manual dispatch, then reads
back disabled state. The API does not return the dispatch body, so the separate
live draft request is labelled separately. A model's approval language cannot
change the persisted pending status. The synthetic local checker exercise is
not an authenticated human action or payment release.

The memory extension separates durable case evidence from model memory.
Completed local stages can be reused after a process restart; an uncertain
remote effect stops for reconciliation. This proves local persistent-disk
recovery, not a multi-machine hosted state store. GPT chat and embedding
deployments support memory extraction and recall; Claude reviews the case using
bounded untrusted recall. The one-hour TTL is a retention control, not a cost cap.

The cascaded voice extension uses synthetic D06 audio. Only new tool events
from the live call can prove the unauthenticated action was denied. A separately
labelled signed bank-app fixture explains step-up authorization locally; it is
not evidence of a real caller's identity. The transcript and recorded audio must
both be checked. Sampling HTTP 400 probes establish model-specific behavior,
while service errors remain explicit failures.

Each notebook shares a USD 0.50 Claude guard with at most four sent requests.
Hosted compute, toolbox execution, GPT memory, speech recognition and synthesis
are separate meters. Where their rates or usage are unavailable, the total
dollar ceiling is explicitly unavailable. Review the
[source audits](references.md#hosted-routine-memory-and-voice-sources),
[cleanup inventory](delivery/cleanup.md#hosted-and-voice-lab-inventory-49-52) and
the per-notebook facilitator run sheets before delivery.

The [hosted and voice checklist](probes/hosted-voice-validation.md) lists the
readbacks, denial checks, audio inspection and separate service-cost receipts.

**Next:** [11 - Microsoft Agent Framework](11-agent-framework.md)
