# Model behaviour

The controls that decide latency and cost: adaptive thinking and effort, streaming, prompt caching measured on a real 10-K excerpt, and where the token limits actually bite.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [06-model-behaviour.md](../docs/06-model-behaviour.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Live validation status (2026-12-15).** These notebooks were updated for the Claude 5.5 models and the 2026-10-21 API version. The live re-run against the workshop project is pending and is tracked in AgentBus task T24 (live run pending (T24)). The notebooks ship without outputs; the dated model evidence they teach from is in [config/compatibility.yaml](../config/compatibility.yaml) and [docs/probes/](../docs/probes/).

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
