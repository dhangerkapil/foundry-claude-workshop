#%% md
# 34 - Claude agents in Foundry Agent Service

**Duration** 30 minutes | **Tier** Core | **Path** Foundry Agent Service

## What you will learn

1. Microsoft Foundry exposes **two** agent APIs on the same project endpoint, and only one of them runs Claude.
2. The legacy `/assistants` API **accepts** a Claude-backed agent (HTTP 200, visible in the portal) and then fails **every run** with `invalid_deployment`. Creation success is not evidence of run compatibility.
3. The newer `/agents` API runs Claude, including server-side tools.
4. An agent created here is a versioned artefact in your project, not a script on someone's laptop.

## Example scenario

You are standing up a card fraud triage desk. Compliance requires that the agent
is a registered, versioned artefact with an owner - not a notebook. All data is
synthetic.

## Note on deletion

Nothing in this lab deletes an agent. Agents you create here stay in the project
so you can open the Foundry portal afterwards and see them. See the comment
block at the bottom of `src/fsi_workshop/foundry_agents.py` for why deletion is
deliberately not implemented.

#%% code
import json, os, sys
from pathlib import Path
from urllib.parse import urlparse
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from fsi_workshop.foundry_agents import (
    agent_name, create_prompt_agent, list_workshop_agents,
    probe_assistants_api, project_endpoint, run_agent,
)
from fsi_workshop.azcli import az_json
from fsi_workshop.config import get_config
from fsi_workshop.evaluation_lab import require_gpt_judge
print("project endpoint:", project_endpoint())
print()
print("The project endpoint is NOT the Anthropic inference base URL.")
print("  inference : https://<resource>.services.ai.azure.com/anthropic")
print("  project   : https://<resource>.services.ai.azure.com/api/projects/<project>")
print("Pointing the Agents SDK at the inference URL returns 404, which reads")
print("like a missing feature rather than a wrong URL.")

#%% md
## 1. Legacy assistants incompatibility

Run this with a Claude deployment and with a GPT deployment in the same session.
Creation succeeds for both. Only GPT executes.

This is the single most expensive thing to discover late. A team can build,
register and demo an agent before finding out the model was never supported,
because nothing fails until a run is attempted.

#%% code
settings, models_cfg = get_config()
claude_deployment = models_cfg.role("sonnet").deployment
claude_probe = probe_assistants_api(claude_deployment)
print(json.dumps(claude_probe, indent=2))

#%% code
resource_name = models_cfg.foundry.resource or (
    urlparse(models_cfg.foundry.anthropic_base_url).hostname or ""
).split(".")[0]
ok, deployments = az_json(
    "cognitiveservices", "account", "deployment", "list",
    "--resource-group", settings.resource_group,
    "--name", resource_name,
)
deployment_rows = deployments if ok and isinstance(deployments, list) else []


def approved_gpt_control(row: dict) -> bool:
    """Workshop policy: a GPT control must be GPT-5.5 or later."""
    model = (row.get("properties") or {}).get("model", {})
    model_id = str(model.get("name", ""))
    try:
        require_gpt_judge(row.get("name", ""), model_id)
    except ValueError:
        return False
    return True


# An explicitly configured control wins; otherwise take the first approved one.
configured = os.getenv("FSI_GPT_CONTROL_DEPLOYMENT", "fsiws-gpt-judge").strip()
approved = sorted(d.get("name", "") for d in deployment_rows if approved_gpt_control(d))
skipped = sorted(
    d.get("name", "") for d in deployment_rows
    if str((d.get("properties") or {}).get("model", {}).get("name", "")).startswith("gpt")
    and not approved_gpt_control(d)
)
if skipped:
    print(f"Skipped {len(skipped)} GPT deployment(s) older than GPT-5.5 (workshop policy).")
gpt_name = configured if configured in approved else (approved[0] if approved else "")
if gpt_name:
    gpt_probe = probe_assistants_api(gpt_name)
    print(json.dumps(gpt_probe, indent=2))
else:
    gpt_probe = {
        "deployment": "<no GPT-5.5+ control deployment>",
        "create_status": "not run",
        "run_status": "not run",
        "run_error_code": "",
    }
    print("No GPT-5.5-or-later control deployment is visible to this identity.")
    print("Recorded reference result: GPT create=200, run=completed.")
    print("The Claude failure is still live evidence; the GPT contrast is not.")

print()
print("=" * 68)
print(f"{'deployment':<20} {'create':<10} {'run':<12} error")
print("-" * 68)
for probe in (claude_probe, gpt_probe):
    print(
        f"{probe['deployment']:<20} "
        f"{str(probe.get('create_status', '-')):<10} "
        f"{str(probe.get('run_status', '-')):<12} "
        f"{probe.get('run_error_code', '')}"
    )
print("=" * 68)
print()
if (
    claude_probe.get("create_status") == 200
    and claude_probe.get("run_status") != "completed"
    and gpt_probe.get("create_status") == 200
    and gpt_probe.get("run_status") == "completed"
):
    print("Read the create column before the run column. Both create calls say 200.")
    print("That is the whole problem: only the GPT control completes its run.")
elif not gpt_name:
    print("No same-project GPT-5.5+ control was available, so do not claim this")
    print("run reproduced both sides. The recorded reference result is printed above.")
else:
    print("This live result differs from the recorded reference result.")
    print("Use the table above as the evidence; do not repeat the expected contrast.")

#%% md
## 2. The API that does work

The newer Agents API is versioned. You create an agent *version* with a
`PromptAgentDefinition`, then invoke it through `responses.create` with an
`agent_reference` in `extra_body`.

Two things to notice in the helper:

* `model_role` is a workshop role (`sonnet` / `opus`), not a raw deployment
  name, so a cohort on a differently-named deployment does not edit every cell.
* Agent names are DNS-label shaped. An underscore returns `invalid_parameters`
  with a message that never names the offending field.

#%% code
agent = create_prompt_agent(
    "nb34-fraud-analyst",
    instructions=(
        "You are an FSI fraud triage analyst for a retail bank. All data is "
        "synthetic. Answer in at most three sentences. If you do not have the "
        "evidence to classify a pattern, say what is missing rather than "
        "guessing."
    ),
    model_role="sonnet",
    description="Notebook 34 fraud triage analyst.",
)
print(f"created: {agent.name} version {agent.version}")
print(f"model:   {agent.definition.model}")
print(f"kind:    {agent.definition.kind}")

#%% code
result = run_agent(
    "nb34-fraud-analyst",
    "Six authorisations of 1.20 USD hit one card token at one merchant inside "
    "90 seconds. Classify the pattern and give the recommended action.",
)
print(result.summary())
print()
print(result.text)

#%% md
## 3. Server-side tools on a Claude agent

These run inside Foundry, not in your notebook. Verified working on Claude:

| Tool | Result | What comes back |
|---|---|---|
| `function` | works | a `function_call` your code must fulfil |
| `code_interpreter` | works | a `code_interpreter_call` plus the answer |
| `web_search` | works | a `web_search_call` plus a cited answer |
| `mcp` | works | see notebook 35 - auth is the awkward part |

`function` is client-side execution: Foundry hands you the call and waits. The
other three execute server-side, which is the point - your notebook does not
need a Python sandbox or an egress path to the web.

#%% code
RISK_TOOL = {
    "type": "function",
    "name": "get_transaction_risk",
    "description": "Return the model risk score (0-100) for one card transaction.",
    "parameters": {
        "type": "object",
        "properties": {"txn_id": {"type": "string"}},
        "required": ["txn_id"],
        "additionalProperties": False,
    },
}
create_prompt_agent(
    "nb34-tools",
    instructions=(
        "You are an FSI analyst. Use get_transaction_risk for anything "
        "transaction-specific. Never invent a risk score."
    ),
    model_role="sonnet",
    tools=[RISK_TOOL],
    description="Notebook 34 agent with an FSI function tool.",
)
tool_run = run_agent("nb34-tools", "What is the risk score for transaction TXN-4471?")
print(tool_run.summary())
print("tool calls:", json.dumps(tool_run.tool_calls, indent=2))
print()
print("Note the output is a function_call and the text is empty. Claude has")
print("asked YOU to run the function. Foundry does not execute it for you.")

#%% md
The next tool uses an automatically managed code-interpreter container. That
tool has an additional session charge beyond model tokens. Microsoft documents
each session as active for up to one hour with a 30-minute idle timeout; concurrent
conversations create separate sessions. The resource inventory and cost notes are
in `docs/delivery/cleanup.md` and `docs/delivery/cost-model.md`.

#%% code
create_prompt_agent(
    "nb34-quant",
    instructions=(
        "You are an FSI quantitative analyst. Use the code interpreter for any "
        "numeric work and show the code. Never report a figure you did not compute."
    ),
    model_role="sonnet",
    tools=[{"type": "code_interpreter", "container": {"type": "auto"}}],
    description="Notebook 34 agent with the Foundry code interpreter.",
)
quant = run_agent(
    "nb34-quant",
    "Daily returns are [0.004, -0.011, 0.006, -0.002, 0.009]. Compute the "
    "annualised volatility assuming 252 trading days. Show the code.",
)
print(quant.summary())
print()
print(quant.text[:900])

#%% md
### Why this matters for a bank

Anthropic's own code execution tool is Anthropic-hosted only and returns 400 on
an Azure-hosted deployment (see the compatibility matrix). The Foundry code
interpreter fills that gap for Claude, and the sandbox runs inside the Azure
boundary rather than at Anthropic.

Be precise about what that does and does not buy you. It changes where the
sandbox runs. It does not, on its own, make the workload compliant - you still
own the data that goes into the prompt.

REJECTED: presenting the Foundry code interpreter as equivalent to Anthropic's
code execution tool, because the file-handling and container-persistence
behaviour differ and a claim of equivalence would not survive a bank's review.

#%% code
create_prompt_agent(
    "nb34-research",
    instructions=(
        "You are an FSI research analyst. Use web search for anything about "
        "current regulation. Always say when a claim is from the web rather "
        "than from internal policy."
    ),
    model_role="sonnet",
    tools=[{"type": "web_search"}],
    description="Notebook 34 agent with server-side web search.",
)
research = run_agent(
    "nb34-research",
    "In two sentences: what is the current status of Basel III endgame in the US?",
)
print(research.summary())
print()
print(research.text[:700])

#%% md
## 4. What is now in your project

These agents persist. Open the Foundry portal, go to Agents, and you will see
them with their versions and their model.

That visibility is the entire argument for using Agent Service rather than a
local loop: an auditor can see what exists, who owns it, and which version was
in force. A `main.py` on a laptop offers none of that.

#%% code
for entry in list_workshop_agents():
    print(f"{entry['name']:<32} {entry['kind']:<8} {entry['model']}")

#%% md
## Checkpoint

You should be able to answer:

1. Which Foundry agent API runs Claude, and what exactly does the other one do
   when you try? (Name the error code.)
2. Why is "creation succeeded" not evidence that an agent works?
3. Which of these execute in Foundry rather than in your notebook: function,
   code interpreter, web search?
4. What is the difference between the project endpoint and the inference
   endpoint, and what happens if you swap them?

## What this lab does not cover

* Deleting agents. Deliberate - see the note in `foundry_agents.py`.
* Toolbox and Skills. That is notebook 35.
* Hosted agents, where you bring your own container and runtime. That is notebook 36.
* The model router. Its Messages API path (preview, `model="auto"`) routes only to
  Anthropic-hosted (hosting version 1) Global Standard Claude deployments in the same
  resource, and a Data Zone router won't route to Claude. Notebook 60 covers it.
* Connected (bring-your-own-gateway) models. Anthropic models use the Messages route,
  and Guardrails, agent memory and Foundry IQ are not supported for connected models.
  Notebook 59 puts an AI Gateway in front of Claude instead.
* Cost. An Agent Service run bills the same tokens as a Messages API call, but
  server-side tools add their own charges that this workshop has not measured.
  Do not quote a figure you have not measured.
