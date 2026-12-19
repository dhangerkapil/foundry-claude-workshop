# Tool use

The tool loop. Claude returns a `tool_use` block, *your* code runs it and returns a `tool_result`. Includes parallel calls, an approval gate before anything acts, and what happens when a tool errors.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [07-tool-use.md](../docs/07-tool-use.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Validation on 16 and 17 December 2026.** Reviewers accepted notebooks 22 to 25. The [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) lists each run, model and cost. Published copies omit outputs.

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Tool use** - 4 notebooks, 105 min. Example scenario: Card-fraud alert triage - concept: [07-tool-use.md](../docs/07-tool-use.md)

| Notebook | What it covers |
| --- | --- |
| [`22-client-tools.ipynb`](22-client-tools.ipynb) | Client-side tools for card-fraud alert triage |
| [`23-parallel-and-tool-choice.ipynb`](23-parallel-and-tool-choice.ipynb) | Parallel tool use and tool choice for fraud triage |
| [`24-approval-before-action.ipynb`](24-approval-before-action.ipynb) | Approval before action for fraud tools |
| [`25-tool-errors-and-limits.ipynb`](25-tool-errors-and-limits.ipynb) | Tool errors and turn ceilings |

**4 notebooks, about 1.8 hours.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `22-client-tools.ipynb`.
