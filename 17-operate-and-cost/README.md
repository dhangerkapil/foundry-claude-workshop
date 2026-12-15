# Operate and cost

This pillar is **designed**. Its notebook names are reserved in the [lab catalog](../config/lab-catalog.yaml); implementations and live validation are still pending. There are no runnable notebooks in this folder yet.

| | |
| --- | --- |
| SDK | `anthropic, azure-ai-projects` |
| Runs where | Your machine, Claude inference and the optional model router |
| Concept background | [15-operate-and-cost.md](../docs/15-operate-and-cost.md) |

## Scenario

S20/S08: Cost per case and resilient contact-centre operations. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Complete token accounting and prepare D08 estate/cost data. The router exercise requires an Anthropic-hosted version 1 Global Standard Claude deployment; avoid load tests.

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
| `60-claude-router-cost-per-case.ipynb` | A measured D08 cost-per-case comparison with the Claude platform cost-control gap documented. | Core |
| `61-quota-resilience-fallback.ipynb` | A bounded retry and fallback policy with token-limit and data-zone evidence. | Core |

Legacy module 20 maps to module 49 (notebook 61); the cost part of legacy module 19 maps to module 48 (notebook 60). The retained IDs are mappings, not extra notebooks.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**0 notebooks, about 0 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
