# Safety and evaluation

Adversarial testing: prompt injection, PII redaction on both sides of the call, grounding and citation scoring, and refusal handling. Thresholds live in `config/eval-thresholds.yaml`.

| | |
| --- | --- |
| SDK | `anthropic` |
| Runs where | Your machine, against the Foundry inference endpoint |
| Concept background | [08-safety-and-evaluation.md](../docs/08-safety-and-evaluation.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

> **Live validation status (2026-12-15).** These notebooks were updated for the Claude 5.5 models and the 2026-10-21 API version. The live re-run against the workshop project is pending and is tracked in AgentBus task T24 (live run pending (T24)). The notebooks ship without outputs; the dated model evidence they teach from is in [config/compatibility.yaml](../config/compatibility.yaml) and [docs/probes/](../docs/probes/).

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Safety and evaluation** - 4 notebooks, 100 min. Example scenario: Consumer banking assistant - concept: [08-safety-and-evaluation.md](../docs/08-safety-and-evaluation.md)

| Notebook | What it covers |
| --- | --- |
| [`26-prompt-injection.ipynb`](26-prompt-injection.ipynb) | Prompt injection in complaint triage |
| [`27-pii-and-redaction.ipynb`](27-pii-and-redaction.ipynb) | PII redaction and two-sided input checks |
| [`28-grounding-and-citation-eval.ipynb`](28-grounding-and-citation-eval.ipynb) | Grounding and citation evaluation for complaint answers |
| [`29-refusals-and-safe-completion.ipynb`](29-refusals-and-safe-completion.ipynb) | Refusals and safe completion handling |

**4 notebooks, about 1.7 hours.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `26-prompt-injection.ipynb`.
