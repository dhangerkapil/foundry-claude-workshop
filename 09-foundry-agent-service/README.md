# Foundry Agent Service

Claude models registered as agents **inside Microsoft Foundry**, rather than called directly through the Messages API. Different runtime, different failure modes, different governance story.

| | |
| --- | --- |
| SDK | `azure-ai-projects`; notebook 36 also inspects `claude-agent-sdk` |
| Runs where | **Inside Foundry** - leaves persistent project resources; charges are usage-based |
| Concept background | [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

**This is the only folder that leaves persistent Foundry project resources.** Every notebook before it runs on your machine against the Foundry *inference* endpoint. These three call the Foundry *project* endpoint - a different API. Notebooks 34 and 35 create or reuse prompt agents and server-side tools; notebook 36 invokes hosted agents that a facilitator deployed beforehand. Hosted CPU and memory are charged during active sessions, including the warm timeout, and then deprovision. Code Interpreter has separate session billing. A registered agent is not indefinite running compute.

**Read [docs/delivery/cleanup.md](../docs/delivery/cleanup.md) before you run notebook 36, not after.** Nothing here deletes an agent - that is deliberate, so a room can inspect what it built and a facilitator can show the same agent twice. It also means nothing is torn down for you.

> **Live validation status (2026-12-15).** These notebooks were updated for the Claude 5.5 models and the 2026-10-21 API version. The live re-run against the workshop project is pending and is tracked in AgentBus task T24 (live run pending (T24)). The notebooks ship without outputs; the dated model evidence they teach from is in [config/compatibility.yaml](../config/compatibility.yaml) and [docs/probes/](../docs/probes/).

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

Notebook 36 imports both SDKs. If you did not use the complete setup command,
sync the workshop environment, including `foundry` and `agent-sdk`, before continuing:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

The facilitator must provision the shared resources before attendees reach this
folder:

```powershell
python scripts/provision_foundry_agents.py
python scripts/deploy_hosted_agent.py
```

The first command creates the Toolbox used by notebook 35. The second deploys
**both** hosted-agent implementations compared in notebook 36 - that is what it
does by default. To deploy just one, pass `--agent messages` or `--agent sdk`.
Both commands are idempotent and preserve existing agents; hosted-agent builds
can take several minutes, so do not make every attendee trigger one.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Claude agents in Foundry Agent Service** - 1 notebook, 30 min. Example scenario: Card fraud triage desk - concept: [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md)

| Notebook | What it covers |
| --- | --- |
| [`34-claude-agents-in-foundry.ipynb`](34-claude-agents-in-foundry.ipynb) | Claude agents in Foundry Agent Service |

**Toolbox and Skills for Claude agents** - 1 notebook, 30 min. Example scenario: Grounded fraud pattern lookup - concept: [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md)

| Notebook | What it covers |
| --- | --- |
| [`35-toolbox-and-skills.ipynb`](35-toolbox-and-skills.ipynb) | Toolbox and Skills for Claude agents |

**Hosted agents - bring your own Claude runtime** - 1 notebook, 40 min. Example scenario: Surveillance analyst assistant on a managed identity - concept: [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md)

| Notebook | What it covers |
| --- | --- |
| [`36-hosted-claude-agent.ipynb`](36-hosted-claude-agent.ipynb) | Hosted agents: bring your own Claude runtime |

**3 notebooks, about 1.7 hours.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `34-claude-agents-in-foundry.ipynb`.
