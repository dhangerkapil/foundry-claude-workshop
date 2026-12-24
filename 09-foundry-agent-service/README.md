# Foundry Agent Service

Claude models registered as agents **inside Microsoft Foundry**, rather than called directly through the Messages API. Different runtime, different failure modes, different governance story.

| | |
| --- | --- |
| SDK | `azure-ai-projects`; notebook 36 also inspects `claude-agent-sdk` |
| Runs where | **Inside Foundry** - leaves persistent project resources; charges are usage-based |
| Concept background | [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

**These labs call the Foundry project endpoint.** Unlike the [local Agent SDK
harness](../08-claude-agent-sdk/README.md), notebooks 34 and 35 create or reuse
registered prompt agents. Notebook 36 invokes hosted agents deployed in advance.
Registration persists after a hosted session ends. Hosted compute is billed
through the warm timeout; Code Interpreter sessions are metered separately.

**Assign a cleanup owner before provisioning.** Record the exact resources
in the [cleanup inventory](../docs/delivery/cleanup.md), including connections,
toolboxes and Search resources shared with later labs. The notebooks do not
remove them. Check for other users before retiring any workshop resource.

> **[24 December 2026 rehearsal](../docs/delivery/customer-rehearsal.md) on `c2a4ae6`:** 34–36 did not run. Compare the API contracts in 34, inspect retry settings in 35 and compare runtime definitions in 36. The hosted targets had been retired.
>
> **Historical validation on 16 and 17 December 2026.** Reviewers accepted notebooks 34 to 36. Hosted container evidence includes service logs. The [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) lists each run, model and cost. Published copies omit outputs.

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

Notebook 36 imports both SDKs. If you did not use the complete setup command,
sync the workshop environment, including `foundry` and `agent-sdk`, before continuing:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

The facilitator prepares shared resources once per project:

- **35:** Follow the [dedicated Search toolbox run sheet](../docs/facilitator/run-sheets/35-toolbox-and-skills.md).
  Confirm the served fraud index and Entra MCP connection. The general
  provisioning script targets a different toolbox.
- **36:** Check the [hosted-agent prerequisites](../docs/facilitator/run-sheets/36-hosted-claude-agent.md).
  If needed, the facilitator deploys both implementations in advance with
  `python scripts/deploy_hosted_agent.py`. Attendees invoke the prepared agents.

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
