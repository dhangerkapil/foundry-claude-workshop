# Secure and govern

This pillar is **designed**. Notebook specs for 57, 58 and 59 are in [`notebooks_src/16-secure-and-govern/`](../notebooks_src/16-secure-and-govern/), with facilitator run sheets in [docs/facilitator/run-sheets](../docs/facilitator/run-sheets/). They are published here as `.ipynb` once each has a recorded live run against the workshop project; until then this folder has no runnable notebooks. Notebook 59 is a facilitator demo: no APIM v2 or AI Gateway was provisioned, so its gateway policies are checked locally only.

| | |
| --- | --- |
| SDK | `anthropic, azure-ai-projects, claude-agent-sdk; separate governance environment` |
| Runs where | Your machine, a dedicated Audit-policy scope and optional AI Gateway |
| Concept background | [14-secure-and-govern.md](../docs/14-secure-and-govern.md) |

## Scenario

S16/S20: Payment maker-checker and governed agent estate. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Prepare the separate Linux x86_64 governance environment for ACS, distinct maker and checker identities and rights for Audit policy in a dedicated workshop scope. Notebook 59 runs locally; only its optional policy-import exercise needs an existing APIM v2 tier or AI Gateway.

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
| `57-runtime-policy-acs-hooks.ipynb` | A policy manifest and hook enforcement receipt for synthetic payment operations. | Core |
| `58-agent-identity-approved-models.ipynb` | An agent-identity evidence pack and an Audit-only approved-model policy result. | Core |
| `59-ai-gateway-claude.ipynb` | APIM policies for Claude token limits, metrics and MCP governance, checked locally. | Extension (facilitator demo) |

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**0 notebooks, about 0 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
