# Capstone: front door to examiner

This pillar is **designed**. Its notebook names are reserved in the [lab catalog](../config/lab-catalog.yaml); implementations and live validation are still pending. There are no runnable notebooks in this folder yet.

| | |
| --- | --- |
| SDK | `anthropic, azure-ai-projects, agent-framework-core` |
| Runs where | Across the workshop services; reuses the previous pillar resources |
| Concept background | [15-operate-and-cost.md](../docs/15-operate-and-cost.md) |

## Scenario

S01-S20: Tidewater Provisions from onboarding to the examiner evidence pack. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Complete the core pillars and prepare the D01-D08 synthetic crosswalk, approval records, evaluations and board export. Reuse each pillar's cleanup inventory and named owner.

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
| `62-front-door-to-examiner.ipynb` | An end-to-end A1 case with citations, approvals, evaluations, cost evidence and a board export. | Core |

Legacy module 21 maps to module 50 (notebook 62). Legacy modules 12, 14, 16 and 17 elsewhere are already covered by built module 13. These retained identifiers are not additional future notebook deliverables.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**0 notebooks, about 0 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
