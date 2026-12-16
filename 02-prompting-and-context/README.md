# Prompting and context

Prompt contracts that hold up under review, why cache ordering decides whether caching works at all, and regression cases that catch prompt drift before a customer does.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [03-prompting-and-context.md](../docs/03-prompting-and-context.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Live validation status (2026-12-15).** These notebooks were updated for the Claude 5.5 models and the 2026-10-21 API version. The live re-run against the workshop project is pending and is tracked in AgentBus task T24 (live run pending (T24)). The notebooks ship without outputs; the dated model evidence they teach from is in [config/compatibility.yaml](../config/compatibility.yaml) and [docs/probes/](../docs/probes/).

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Prompting and context engineering** - 4 notebooks, 70 min. Example scenario: 10-K risk-factor analysis - concept: [03-prompting-and-context.md](../docs/03-prompting-and-context.md)

| Notebook | What it covers |
| --- | --- |
| [`06-prompt-contracts.ipynb`](06-prompt-contracts.ipynb) | Prompt contracts for grounded risk analysis |
| [`07-cache-ordering.ipynb`](07-cache-ordering.ipynb) | Cache ordering: stable text first or no cache hit |
| [`08-long-context.ipynb`](08-long-context.ipynb) | Needle-in-context retrieval method |
| [`09-regression-cases.ipynb`](09-regression-cases.ipynb) | Regression cases for prompt drift |

**4 notebooks, about 70 minutes.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `06-prompt-contracts.ipynb`.
