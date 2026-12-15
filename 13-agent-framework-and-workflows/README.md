# Agent Framework and workflows

This pillar is **designed**. Its notebook names are reserved in the [lab catalog](../config/lab-catalog.yaml); implementations and live validation are still pending. There are no runnable notebooks in this folder yet.

| | |
| --- | --- |
| SDK | `agent-framework-anthropic, agent-framework-core` |
| Runs where | Your machine, against the Foundry inference endpoint; optional A2A endpoints |
| Concept background | [11-agent-framework.md](../docs/11-agent-framework.md) |

## Scenario

S06/S13/S02: AML investigation, research and KYC orchestration. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Complete Claude tools and approval gates; install the exact Agent Framework package pins, prepare D03 AML cases and use an A2A connection only for the extension.

Use the complete workshop environment from the repository root so dependencies remain available across pillars:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

The catalog's `requires_extras` names the declared dependency groups for each planned module. Resource prerequisites and service-specific packages will be verified by its implementation task; the skeleton does not claim they have been provisioned or tested.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Planned exercises

These filenames are reservations, not download links. Catalog durations are estimates until the notebook has been run live.

| Reserved notebook | Planned outcome | Delivery |
| --- | --- | --- |
| `45-agent-framework-claude.ipynb` | An AnthropicFoundryClient agent with tools, sessions and middleware. | Core |
| `46-aml-sar-workflow.ipynb` | A deterministic D03 investigation workflow with checkpoints and investigator approval. | Core |
| `47-harness-research-assistant.ipynb` | A bounded research harness that uses skills and MCP over synthetic portfolio data. | Core |
| `48-a2a-kyc-orchestration.ipynb` | A KYC orchestrator that delegates sanctions and adverse-media checks over A2A. | Extension |

Legacy modules 09 and 10 map to modules 33 and 34 (notebooks 45 and 46); they do not add duplicate notebook deliverables.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**0 notebooks, about 0 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
