# Structured outputs

Getting JSON a downstream system can consume: prompt contracts, tool-schema enforcement, enums with one validation retry, and batch extraction under a budget guard.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [04-structured-outputs.md](../docs/04-structured-outputs.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Validation on 16 and 17 December 2026.** Reviewers accepted notebooks 10 to 13. The [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) lists each run, model and cost. Published copies omit outputs.

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Structured outputs** - 4 notebooks, 110 min. Example scenario: KYC onboarding extraction - concept: [04-structured-outputs.md](../docs/04-structured-outputs.md)

| Notebook | What it covers |
| --- | --- |
| [`10-json-from-prompt.ipynb`](10-json-from-prompt.ipynb) | JSON from a prompt contract |
| [`11-tool-schema-enforcement.ipynb`](11-tool-schema-enforcement.ipynb) | Tool schema enforcement for KYC extraction |
| [`12-enums-and-validation.ipynb`](12-enums-and-validation.ipynb) | Enums, required fields and one validation retry |
| [`13-batch-extraction.ipynb`](13-batch-extraction.ipynb) | Batch KYC extraction with a budget guard |

**4 notebooks, about 1.8 hours.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `10-json-from-prompt.ipynb`.
