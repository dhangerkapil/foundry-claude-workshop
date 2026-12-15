# Evaluate, observe and improve

This pillar is **designed**. Its notebook names are reserved in the [lab catalog](../config/lab-catalog.yaml); implementations and live validation are still pending. There are no runnable notebooks in this folder yet.

| | |
| --- | --- |
| SDK | `azure-ai-projects, azure-monitor-opentelemetry, azure-ai-evaluation` |
| Runs where | Your machine and Foundry evaluation services; telemetry and judge usage charges |
| Concept background | [13-evaluate-observe-improve.md](../docs/13-evaluate-observe-improve.md) |

## Scenario

S20/S01/S19: Model-risk evidence, complaints and suitability review. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Prepare synthetic held-out cases, App Insights and a supported GPT judge. Red teaming requires Python 3.13 or earlier; the release gate uses the separate governance environment.

Use the complete workshop environment from the repository root so dependencies remain available across pillars:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

The catalog's `requires_extras` names the declared dependency groups for each planned module. Resource prerequisites and service-specific packages will be verified by its implementation task; the skeleton does not claim they have been provisioned or tested.

ASSERT and ACS are installed through the separate [governance project](../governance/README.md), not these root extras. ACS execution requires Linux x86_64; use its Python 3.13 environment for the runtime-policy or release-gate exercises.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Planned exercises

These filenames are reservations, not download links. Catalog durations are estimates until the notebook has been run live.

| Reserved notebook | Planned outcome | Delivery |
| --- | --- | --- |
| `53-claude-tracing-insights.ipynb` | An end-to-end trace and external-agent registration with a qualified Insights result. | Core |
| `54-cloud-fsi-evaluations.ipynb` | A multi-turn evaluation report with a custom FSI rubric and a separate GPT judge. | Core |
| `55-red-team-claude.ipynb` | A documented local-callback and cloud-target red-team assessment over synthetic cases. | Core |
| `56-release-gate.ipynb` | An optimizer candidate comparison that passes a held-out ASSERT/ACS gate before approval. | Extension |

Legacy module 19 is split between tracing here in module 41 (notebook 53) and cost in module 48 (notebook 60). Its retained ID does not add another notebook.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**0 notebooks, about 0 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
