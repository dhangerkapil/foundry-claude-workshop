# Tools, MCP and skills

This pillar is **designed**. Its notebook names are reserved in the [lab catalog](../config/lab-catalog.yaml); implementations and live validation are still pending. There are no runnable notebooks in this folder yet.

| | |
| --- | --- |
| SDK | `anthropic, azure-ai-projects` |
| Runs where | Your machine and Foundry project tools; persistent toolboxes and skills |
| Concept background | [07-tool-use.md](../docs/07-tool-use.md) |

## Scenario

S16/S05/S04/S06: Payment exceptions, fraud triage and credit or SAR drafting. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Complete the tool loop and Foundry Agent Service introductions; prepare a synthetic AI Search index and the D02 transactions.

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
| `38-foundry-toolbox-for-claude.ipynb` | A versioned read-only toolbox promoted to a stable MCP endpoint. | Core |
| `39-foundry-skills-over-mcp.ipynb` | Versioned credit-memo and SAR-narrative instructions served as MCP resources. | Core |
| `40-read-only-banking-mcp.ipynb` | A least-privilege banking MCP server over D02 with an auditable approval boundary. | Core |

Legacy module 15 is retained as a mapping to module 26 (notebook 38), not a separate future notebook.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**0 notebooks, about 0 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
