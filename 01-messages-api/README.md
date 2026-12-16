# Messages API

Prove which Claude you are actually talking to, authenticate with Entra ID, and learn to read the three failure modes that look alike. Start here.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [01-models-and-hosting.md](../docs/01-models-and-hosting.md), [02-messages-api.md](../docs/02-messages-api.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Live validation status (2026-12-15).** These notebooks were updated for the Claude 5.5 models and the 2026-10-21 API version. The live re-run against the workshop project is pending and is tracked in AgentBus task T24 (live run pending (T24)). The notebooks ship without outputs; the dated model evidence they teach from is in [config/compatibility.yaml](../config/compatibility.yaml) and [docs/probes/](../docs/probes/).

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Architecture and hosting** - 1 notebook, 20 min. Example scenario: Bank architecture review board - concept: [01-models-and-hosting.md](../docs/01-models-and-hosting.md)

| Notebook | What it covers |
| --- | --- |
| [`01-hosting-and-capacity-probe.ipynb`](01-hosting-and-capacity-probe.ipynb) | Which Claude am I actually running, and what does it cost me? |

**Messages API** - 4 notebooks, 60 min. Example scenario: Customer-service complaint classification - concept: [02-messages-api.md](../docs/02-messages-api.md)

| Notebook | What it covers |
| --- | --- |
| [`02-first-call.ipynb`](02-first-call.ipynb) | Your first Entra-authenticated Claude call on Microsoft Foundry |
| [`03-token-counting.ipynb`](03-token-counting.ipynb) | Count tokens before you spend on Microsoft Foundry |
| [`04-failure-modes.ipynb`](04-failure-modes.ipynb) | Failure modes that do not look alike |
| [`05-improving-the-prompt.ipynb`](05-improving-the-prompt.ipynb) | Improve the complaint triage prompt |

**5 notebooks, about 80 minutes.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `01-hosting-and-capacity-probe.ipynb`.
