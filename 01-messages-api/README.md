# Messages API

Check which Claude deployment you are using, authenticate with Entra ID, and learn to read the three failure modes that look alike. Start here.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [01-models-and-hosting.md](../docs/01-models-and-hosting.md), [02-messages-api.md](../docs/02-messages-api.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **[24 December 2026 rehearsal](../docs/delivery/customer-rehearsal.md) on `c2a4ae6`:** all five control-plane cells in 01 ran without inference, but ambiguous quota evidence left hosting unverified. Check the deployment version rather than inferring hosting from a capacity estimate.
>
> **Historical validation on 16 and 17 December 2026.** Reviewers accepted notebooks 01 to 05. The [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) lists each run, model and cost. Published copies omit outputs.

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
