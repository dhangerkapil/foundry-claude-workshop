# Model behaviour

The controls that decide latency and cost: adaptive thinking and effort, streaming, prompt caching measured on a real 10-K excerpt, and where the token limits actually bite.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [06-model-behaviour.md](../docs/06-model-behaviour.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Validation on 16 and 17 December 2026.** Reviewers accepted notebooks 18 to 21. The [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) lists each run, model and cost. Published copies omit outputs.

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Model behaviour and context efficiency** - 4 notebooks, 115 min. Example scenario: Fraud operations and credit-risk workloads - concept: [06-model-behaviour.md](../docs/06-model-behaviour.md)

| Notebook | What it covers |
| --- | --- |
| [`18-thinking-and-effort.ipynb`](18-thinking-and-effort.ipynb) | Adaptive thinking and effort |
| [`19-streaming.ipynb`](19-streaming.ipynb) | Streaming messages |
| [`20-prompt-caching-measured.ipynb`](20-prompt-caching-measured.ipynb) | Prompt caching measured on a 10-K excerpt |
| [`21-token-counting-and-limits.ipynb`](21-token-counting-and-limits.ipynb) | Token counting and shared limits |

**4 notebooks, about 1.9 hours.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `18-thinking-and-effort.ipynb`.
