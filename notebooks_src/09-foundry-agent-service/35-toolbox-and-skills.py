#%% md
# 35 - Toolbox and Skills for Claude agents

**Duration** 30 minutes | **Tier** Core | **Path** Foundry Agent Service

## What you will learn

1. A Foundry **Toolbox** is Foundry-homed but not Foundry-bound: it is governed in your project and exposed over MCP, so a Claude agent - or any MCP client - can consume it.
2. Attaching a Toolbox to a Claude agent works, but the authentication is awkward and the working form has a real expiry problem you must not hide from a customer.
3. **Skills** say *how* a task is performed; **tools** say *what* can be called. A skill is versioned and immutable, which is the property change control cares about.
4. Two measured failure modes: `headers` is rejected outright, and `tool_search` turns a zero-result query into a run-ending 400.

## Example scenario

The fraud desk needs its pattern definitions to come from an authoritative
internal index rather than from model recall, and its procedure to be a
versioned document rather than a paragraph pasted into a system prompt.

## Before you start

The facilitator must provision the shared Toolbox once:

```powershell
python scripts/provision_foundry_agents.py
```

The script is idempotent and does not delete existing agents. If it has not
run, the first Toolbox lookup below fails because there is nothing to retrieve.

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
from fsi_workshop.auth import redact_token
TOOLBOX_NAME = "fsi-claude-toolbox"
print("toolbox MCP endpoint:")
print(" ", toolbox_mcp_url(TOOLBOX_NAME))
print()
print("The ?api-version=v1 suffix is REQUIRED. Without it the endpoint answers")
print("400 while the agent is still enumerating tools, and the error text talks")
print("about the request being rejected rather than about the version.")

#%% md
## 1. What is already in the project

Run `python scripts/provision_foundry_agents.py` once before this lab. It
creates the toolbox and the agents used below.

### A silent failure worth knowing before you debug one

`toolboxes.create_version()` does **not** promote the new version to default.
Consumers resolve a toolbox by name and get `default_version`, so a toolbox you
have edited three times still serves version 1 - and your fix appears to have
done nothing at all. There is no warning.

`create_toolbox()` in `fsi_workshop.foundry_agents` promotes by default for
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
print(json.dumps(version.as_dict(), indent=2))

#%% md
## 2. Toolbox authentication - the part that costs an afternoon

Both the agent and the toolbox live in the same project. You would reasonably
expect that to be enough. It is not.

Three forms, all measured against the live endpoint:

| Form | Result |
|---|---|
| no credential | `401 PermissionDenied` at tool enumeration |
| `headers: {"Authorization": "Bearer ..."}` | **rejected at create**: "Headers that can include sensitive information are not allowed in the headers property for MCP tools. Use project_connection_id instead." |
| `authorization: "<raw token>"` | **works** - note there is no `Bearer ` prefix |

There is a fourth runtime constraint. `description` is accepted on an MCP tool at **create**
time and rejected at **run** time with `Unknown parameter: 'tools[0].description'`.
The agent therefore stores cleanly and only fails when somebody invokes it.

### The downside you must state, not hide

The `authorization` form captures a bearer token into the stored agent version.
Entra access tokens last about an hour. So:

* the agent stops being able to reach its own toolbox after roughly an hour, and
* a short-lived secret is now sitting in an agent definition that every other
  project member can read.

REJECTED: presenting `authorization` as the recommended pattern. It is the form
that works in a lab. For anything beyond a lab, register the toolbox behind a
project connection and reference it with `project_connection_id`, so the service
holds the credential and refreshes it.

#%% code
tool = toolbox_mcp_tool(TOOLBOX_NAME, server_label="fsi_toolbox")
redacted = dict(tool)
redacted["authorization"] = redact_token(redacted["authorization"])
print(json.dumps(redacted, indent=2))
print()
print("Fields NOT present, on purpose:")
print("  headers      - rejected by the service")
print("  description  - accepted at create, rejected at run")

#%% md
## 3. A Claude agent calling the Toolbox

The toolbox holds an `azure_ai_search` tool grounded on an existing example index.
Watch the `output_types` in the result: `mcp_list_tools` shows the agent
discovering the toolbox, then each `mcp_call` is a real grounded lookup.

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

### Known defect on this resource, verified 2026-08-31

Creating a skill version returns **HTTP 500 `server_error`** every time, on both
the SDK path and the documented REST route with `Foundry-Features: Skills=V1Preview`.
Three consecutive attempts with distinct names all failed, while GET on an
existing skill version succeeded in the same session - so the read path works
and the write path does not.

The failure also leaves a mess: the skill registers with `latest_version: 1`
while `list_versions` stays empty and the skill sits in state `Creating`. Every
later attempt on that name returns `conflict` instead of repeating the 500, so
the original cause is easy to lose.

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

Measured on 2026-08-31 with this toolbox: a broad question ("list the tools
available to you") made the model call `tool_search`, which matched nothing and
returned

```
400 An error occurred invoking 'tool_search': No tools matched query
    'tools available'. Try a broader query.
```

That 400 **ends the whole run**. A zero-result search became a hard failure
rather than an empty result the model could reason about.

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
2. Which MCP auth field works, which is rejected outright, and what is the
   operational cost of the one that works?
3. What is the difference between a tool and a skill, and which one shows up in
   `tools/list`?
4. Under what conditions does `tool_search` make a run worse rather than better?

## What this lab does not cover

* `project_connection_id` auth for the toolbox, which is the pattern you should
  actually use beyond a lab. It needs a connection this workshop does not create.
* Consent flows (`CONSENT_REQUIRED`), which are handled during the run rather
  than at connection time.
* Skill *creation*, because it is currently broken on this resource. When the
  500 clears, `create_skill()` in `fsi_workshop.foundry_agents` is ready.
