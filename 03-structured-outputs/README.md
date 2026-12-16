# Structured outputs

Getting JSON a downstream system can consume: prompt contracts, tool-schema enforcement, enums with one validation retry, and batch extraction under a budget guard.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [04-structured-outputs.md](../docs/04-structured-outputs.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Live validation status (2026-12-15).** These notebooks were updated for the Claude 5.5 models and the 2026-10-21 API version. The live re-run against the workshop project is pending and is tracked in AgentBus task T24 (live run pending (T24)). The notebooks ship without outputs; the dated model evidence they teach from is in [config/compatibility.yaml](../config/compatibility.yaml) and [docs/probes/](../docs/probes/).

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
