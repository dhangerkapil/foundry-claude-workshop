#%% md
# 35 - Toolbox and Skills for Claude agents

**Duration** 30 minutes | **Tier** Core | **Path** Foundry Agent Service

## What you will learn

1. A Foundry **Toolbox** is Foundry-homed but not Foundry-bound: it is governed in your project and exposed over MCP, so a Claude agent - or any MCP client - can consume it.
2. Attaching a Toolbox to a Claude agent needs an Entra-authenticated **project connection**: the agent stores a connection reference (`project_connection_id`), never a token, and the service holds and refreshes the credential.
3. **Skills** say *how* a task is performed; **tools** say *what* can be called. A skill is versioned and immutable, which is the property change control cares about.
4. Two measured failure modes: `headers` is rejected outright, and `tool_search` turns a zero-result query into a run-ending 400.

## Example scenario

The fraud desk needs its pattern definitions to come from an authoritative
internal index rather than from model recall, and its procedure to be a
versioned document rather than a paragraph pasted into a system prompt.

## Before you start

The facilitator prepares the [dedicated Search toolbox](../docs/facilitator/run-sheets/35-toolbox-and-skills.md)
once per project. It searches four synthetic pattern definitions and works
without a skill upload. The general provisioning script targets a different toolbox.

Set `FSI_TOOLBOX_MCP_CONNECTION=fsiws-nb35-fraud-user-mcp` in `.env`, or use the name
of your project's equivalent Entra connection. Its identity needs access to the
toolbox at the URL printed below. Check the served index and the connection
before running section 3, the only section that calls a model.

#%% code
import json, os, sys
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from fsi_workshop.foundry_agents import (
    create_prompt_agent, list_skills, project_client, run_agent,
    toolbox_mcp_tool, toolbox_mcp_url,
)
from fsi_workshop.toolbox_binding import check_toolbox_connection
TOOLBOX_NAME = "fsiws-nb35-fraud-toolbox"
SEARCH_INDEX = "fsiws-nb35-fraud-patterns"
print("toolbox MCP endpoint:")
print(" ", toolbox_mcp_url(TOOLBOX_NAME))
print()
print("The ?api-version=v1 suffix is REQUIRED. Without it the endpoint answers")
print("400 while the agent is still enumerating tools, and the error text talks")
print("about the request being rejected rather than about the version.")

#%% md
## 1. What is already in the project

Check the toolbox's default version for the fraud index. Section 3 creates
or reuses the agent that calls this version.

### A silent failure worth knowing before you debug one

`toolboxes.create_version()` does **not** promote the new version to default.
Consumers resolve a toolbox by name and get `default_version`, so a toolbox you
have edited three times still serves version 1 - and your fix appears to have
done nothing at all. There is no warning.

Promote explicitly with `client.toolboxes.update(name, default_version=...)`.
`create_toolbox()` in `fsi_workshop.foundry_agents` does that by default for
exactly this reason. Print `default_version` below and confirm it is the version
you think you are using.

#%% code
client = project_client()
print("toolboxes:")
for tb in client.toolboxes.list():
    print(f"  {tb.name} (default version {tb.default_version})")
print()
default = client.toolboxes.get(TOOLBOX_NAME).default_version
all_versions = [v.version for v in client.toolboxes.list_versions(TOOLBOX_NAME)]
print(f"{TOOLBOX_NAME}: versions {all_versions}, serving default {default}")
version = client.toolboxes.get_version(TOOLBOX_NAME, default)
print()
definition = version.as_dict()
indexes = [
    index
    for item in definition.get("tools", [])
    if item["type"] == "azure_ai_search"
    for index in item["azure_ai_search"]["indexes"]
]
if len(definition["tools"]) != 1 or len(indexes) != 1 or indexes[0].get("index_name") != SEARCH_INDEX:
    raise RuntimeError(f"The served toolbox must search {SEARCH_INDEX}. Check the default version.")
# Keep the subscription and project path out of the displayed connection ID.
search_id = indexes[0]["project_connection_id"]
indexes[0]["project_connection_id"] = ".../" + search_id.rsplit("/", 1)[-1]
print(json.dumps(definition, indent=2))

#%% md
## 2. Toolbox authentication - the part that costs an afternoon

Both the agent and the toolbox live in the same project. You would reasonably
expect that to be enough. It is not: the agent runtime calls the toolbox's MCP
endpoint as a separate client and needs a credential for it.

| Form | Result |
|---|---|
| no credential | `401 PermissionDenied` at tool enumeration (measured) |
| `headers: {"Authorization": "Bearer ..."}` | **rejected at create** (measured): "Headers that can include sensitive information are not allowed in the headers property for MCP tools. Use project_connection_id instead." |
| `authorization: "<raw token>"` | History only: worked in the August 2026 lab, but stores an Entra token that expires in about an hour inside an agent definition every project member can read. `create_prompt_agent()` now refuses it. |
| `tools` override at `run_agent()` time | **rejected** with HTTP 400 by the agent-bound Responses endpoint, so a fresh token cannot be injected per run either |
| `project_connection_id: "<connection id>"` | **the workshop pattern**: the agent stores only a reference; the service holds and refreshes the Entra credential |

One more constraint: on older runtimes `description` was accepted on an MCP tool
at **create** time and rejected at **run** time with
`Unknown parameter: 'tools[0].description'`, so the helper leaves it out.

This lab uses `UserEntraToken`. Foundry calls the toolbox as the signed-in user.
Each user needs permission to access the toolbox. The toolbox then uses its
own Azure AI Search connection to read the synthetic index. Give each identity
only the access it needs.

The cell reads connection metadata with `include_credentials=False`. The SDK
omits the audience, so the helper also reads the Azure Resource Manager (ARM)
connection properties. It checks the RemoteTool category, Entra credential
type, exact target and `https://ai.azure.com` audience before any model call.

REJECTED: storing a bearer token in the agent definition, even "just for the
lab". It fails silently after an hour and exposes a credential to every reader
of the agent.

#%% code
connection_name = os.getenv("FSI_TOOLBOX_MCP_CONNECTION", "").strip()
if not connection_name:
    raise RuntimeError(
        "Set FSI_TOOLBOX_MCP_CONNECTION in .env to the name of the project's "
        "Entra-authenticated Toolbox connection (see 'Before you start')."
    )
connection = client.connections.get(connection_name, include_credentials=False)
auth_kind = check_toolbox_connection(connection, TOOLBOX_NAME)
print(f"connection {connection_name!r}: credential type {auth_kind}")

tool = toolbox_mcp_tool(
    TOOLBOX_NAME, server_label="fsi_toolbox", project_connection_id=connection.id,
)
shown = dict(tool)
# The connection ID is not a secret, but it embeds subscription and resource
# names, so show only its last segment.
shown["project_connection_id"] = ".../" + tool["project_connection_id"].rsplit("/", 1)[-1]
print(json.dumps(shown, indent=2))
print()
print("Fields NOT present, on purpose:")
print("  authorization - would store an expiring token in the agent definition")
print("  headers       - rejected by the service")
print("  description   - rejected at run time on older runtimes")

#%% md
## 3. A Claude agent calling the Toolbox

The `azure_ai_search` tool looks up synthetic fraud indicators. Check that
`mcp_list_tools` appears, that at least one `mcp_call` succeeded, and that the
answer matches the retrieved record. A failed call can appear in a completed run.

#%% code
create_prompt_agent(
    "nb35-grounded-fraud",
    instructions=(
        "You are an FSI fraud analyst. Ground every factual claim about fraud "
        "patterns in your search tool rather than recalling it. If the search "
        "returns nothing relevant, say so instead of filling the gap from "
        "memory. Be concise."
    ),
    model_role="sonnet",
    tools=[tool],
    description="Notebook 35 Claude agent bound to the FSI Toolbox over MCP.",
)
grounded = run_agent(
    "nb35-grounded-fraud",
    "What are the indicators of card-testing fraud? Use your search tool and "
    "say what it returned.",
)
print(grounded.summary())
print()
print(grounded.text[:1200])

#%% md
### Reading the output types

`mcp_list_tools` appearing once and `mcp_call` appearing several times is the
evidence that this is a real MCP session, not the model improvising. If you see
only `message`, the agent answered from recall and your grounding did nothing -
which is exactly the failure a bank cares about and exactly the one that looks
fine in a demo.

#%% code
print("output types:", grounded.output_types)
print()
print("mcp_list_tools present:", "mcp_list_tools" in grounded.output_types)
print("mcp_call count:        ", grounded.output_types.count("mcp_call"))
print("run and tool calls OK:", grounded.ok)
if "mcp_call" not in grounded.output_types:
    print()
    print("WARNING: no tool call happened. The answer above is model recall.")

#%% md
## 4. Skills - versioned procedure, not prompt text

A skill is a markdown procedure with a version. Attached to a toolbox, it is
exposed to MCP clients as a **resource** with URI `skill://{name}`, not as a
tool. The client must support MCP Resources to discover it.

The distinction that matters:

* a **tool** is a thing the model may call
* a **skill** is a procedure the model should follow when it does

For a bank the useful property is immutability. You can point at the exact
procedure text that was in force on the day a decision was made.

Skills are generally available in `azure-ai-projects` 2.12 on `client.skills`
(no preview feature header).

### Known environment prerequisite, re-probed 2026-12-15

In August, creating a skill version returned **HTTP 500 `server_error`** every
time. On the GA path in December the generic 500 is gone: the package upload now
fails with a specific **HTTP 403** from the project's linked storage account when
that account has public network access disabled and no private endpoint
(`docs/probes/2026-12-15-skills-create.md`). That is an environment prerequisite,
not a Claude limitation.

The failure still leaves a mess: the skill registers while no version is
readable and it sits in state `Creating`. Every later attempt on that name
returns `409 conflict` instead of repeating the 403, so the original cause is
easy to lose.

The provisioning script does not substitute another skill. When the create
fails, `provision_foundry_agents.py` stops with `PROVISION FAILED` and the
service error; for a storage 403 or a skill stuck in `Creating` it also names
the storage prerequisite. No toolbox is built on a stand-in. This lab shows the
real state rather than a happy path.

#%% code
print("skills in project:")
for name in list_skills(client=client):
    print(" ", name)
print()
attached = [getattr(s, "name", "?") for s in (version.skills or [])]
print("skills attached to", TOOLBOX_NAME, "->", attached)
print()
print("Skills are exposed to MCP clients as resources, URI skill://<name>.")
print("They do not appear in tools/list. Calling resources/list is how you")
print("confirm discovery.")

#%% md
## 5. Tool search - measure before you add it

`toolbox_search` exists so a toolbox with dozens of tools does not flood the
model's context. It is not free to include.

Re-probed on 2026-12-15 (`docs/probes/2026-12-15-toolbox-zero-match.md`): called
directly over MCP, a zero-match `tool_search` returns HTTP 200 with
`isError: true` and "No tools matched query ... Try a broader query." Inside a
prompt agent, Claude Haiku 5.5 and a GPT control agent alike, the agent runtime
turns that tool error into `tool_user_error` and **ends the whole run** with no
answer. A matching search ("arithmetic") completes normally.

So a zero-result search is still a hard failure in the agent runtime rather than
an empty result the model could reason about. A client runtime (Agent Framework
`FoundryToolbox`, notebook 38) can surface the MCP error to Claude instead.

REJECTED: including `ToolSearchToolboxTool()` in this workshop's toolbox,
because with one tool it earns nothing and it converts an ordinary question into
a failed run. Add it when a toolbox genuinely has enough tools to flood context,
and test the no-match path before you ship it.

#%% code
print("tools in this toolbox:", [getattr(t, "type", "?") for t in (version.tools or [])])
print()
print("tool_search is deliberately absent. See the REJECTED note above.")
client.close()

#%% md
## Checkpoint

1. Why can a Claude Agent SDK process on a laptop use a Foundry Toolbox?
2. Which MCP auth field does this lab use, which is rejected outright, and why
   is a stored raw token worse than a project connection?
3. What is the difference between a tool and a skill, and which one shows up in
   `tools/list`?
4. Under what conditions does `tool_search` make a run worse rather than better?

## What this lab does not cover

* Creating the Toolbox connection and granting its identity access. That is a
  facilitator prerequisite (see "Before you start"), not a learner step.
* Consent flows (`CONSENT_REQUIRED`), which are handled during the run rather
  than at connection time.
* Skill *creation*, because the project's storage prerequisite blocks it on the
  validation resource (403, see above). When the storage account is reachable,
  `create_skill()` in `fsi_workshop.foundry_agents` is ready. Notebook 39 covers
  skills over MCP.
