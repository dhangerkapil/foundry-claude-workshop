# Documents and citations

Feeding Claude real documents - base64 images, PDF blocks, and native citations over a filing excerpt, plus a compatibility probe for search result blocks.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [05-documents-and-citations.md](../docs/05-documents-and-citations.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Live validation status (2026-12-15).** These notebooks were updated for the Claude 5.5 models and the 2026-10-21 API version. The live re-run against the workshop project is pending and is tracked in AgentBus task T24 (live run pending (T24)). The notebooks ship without outputs; the dated model evidence they teach from is in [config/compatibility.yaml](../config/compatibility.yaml) and [docs/probes/](../docs/probes/).

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Documents, vision and citations** - 4 notebooks, 85 min. Example scenario: Insurance claim documents and bank filing citations - concept: [05-documents-and-citations.md](../docs/05-documents-and-citations.md)

| Notebook | What it covers |
| --- | --- |
| [`14-vision-and-images.ipynb`](14-vision-and-images.ipynb) | Vision input with a base64 image |
| [`15-pdf-documents.ipynb`](15-pdf-documents.ipynb) | PDF document blocks on the Foundry endpoint |
| [`16-citations.ipynb`](16-citations.ipynb) | Native citations over a filing excerpt |
| [`17-search-result-blocks.ipynb`](17-search-result-blocks.ipynb) | Search result blocks, and the citations-on-user-text 400 |

**4 notebooks, about 85 minutes.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `14-vision-and-images.ipynb`.
