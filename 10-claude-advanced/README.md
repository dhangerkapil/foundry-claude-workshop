# Claude advanced

This pillar provides notebook 37 and its facilitator run sheet. **Live run pending (T24).** Catalog `built` status records the generated notebook and offline acceptance; it does not establish a successful end-to-end service run. Feature acceptance on Hosted on Azure was probed live on 2026-12-15 and is recorded in [the probe note](../docs/probes/2026-12-15-long-running-claude.md); the full notebook run is T24's sequential live validation.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [06-model-behaviour.md](../docs/06-model-behaviour.md) |

## Scenario

S04: Credit memo and covenant monitoring. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Complete model behaviour and context exercises; use a Claude deployment supporting the documented beta features.

Use the complete workshop environment from the repository root so dependencies remain available across pillars:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

Notebook 37 needs no extra dependency group (`requires_extras: []`) and no new Azure resource: it uses the `small` role's existing Claude Haiku 5.5 deployment.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Exercises

Catalog durations are estimates until the notebook has been run live.

| Notebook | Outcome | Delivery |
| --- | --- | --- |
| `37-long-running-claude.ipynb` | A 60,000-token S04 credit review measured with and without compaction, a task-budgeted covenant memo, per-message effort, a message thread, and four negative tests. Run sheet: [37](../docs/facilitator/run-sheets/37-long-running-claude.md). | Core |

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Long-running Claude: compaction, task budgets, threads and effort** - 1 notebook, 45 min. Example scenario: S04: Credit memo and covenant monitoring - concept: [06-model-behaviour.md](../docs/06-model-behaviour.md)

| Notebook | What it covers |
| --- | --- |
| [`37-long-running-claude.ipynb`](37-long-running-claude.ipynb) | Long-running Claude: compaction, task budgets, threads and effort |

**1 notebooks, about 45 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
