# Responsible AI guidance

This document describes the responsible-AI approach for running Claude models in consequential scenarios on Microsoft Foundry. It is guidance for a PoC. It is not legal advice, regulatory advice, or a substitute for a formal model risk management process.

---

## Shared responsibility

Running a large language model in a regulated context involves multiple parties, each responsible for different aspects.

| Party | Responsible for |
|-------|----------------|
| Anthropic | Model behaviour, safety training, and model-level policies. |
| Microsoft | Platform controls on Microsoft Foundry - endpoint security, deployment configuration, RAI policy attachment, data residency, and infrastructure. |
| Customer (workshop learner or their organisation) | Use-case fitness assessment, human oversight, record-keeping, regulatory compliance, and any consequential decisions that the model's output informs. |

No party's controls substitute for another's. This workshop operates at the customer layer. It implements application-layer controls; it does not replicate or verify platform-layer or model-layer controls.

---

## Why every lab is advisory-only

Every lab in this workshop is advisory-only by design: no notebook lets the model take a consequential business action - flagging a transaction, dispositioning an alert, issuing a credit recommendation, sending a communication - without a human approving it first.

Two scope qualifications apply. The Claude Agent SDK notebooks (30-33) give the model file-system tools inside a bounded working directory, so it does write files there without a per-file prompt; the boundary is the permission model demonstrated in notebook 32, not a maker-checker step. And the Foundry Agent Service notebooks (34-36) create Azure resources - agents and threads - as a normal part of running the notebook. Those are infrastructure writes made by the notebook author, not consequential decisions made by the model, but they cost money and must be cleaned up. See [`docs/delivery/cleanup.md`](../delivery/cleanup.md).

The mechanism is the maker-checker approval ledger in `src/fsi_workshop/approvals.py`. Every proposed action is recorded, a human is prompted to approve or reject it, and only an approved action is executed. The ledger is append-only in the session and the approval state is immutable after it is written.

REJECTED: allowing the model to execute tool calls autonomously in a single pass, because the example scenarios involve consequential actions (flagging a transaction, generating a credit recommendation, sending a communication) where a false positive or hallucinated output has real consequences. Maker-checker adds latency but is the appropriate pattern for advisory PoC work.

---

## Risks illustrated by the examples

The following risks are concrete in the regulated examples used by this workshop. They are stated plainly, not softened.

| Risk | Description |
|------|-------------|
| Unfair or discriminatory outcomes | A model prompted with credit or underwriting data may produce outputs that correlate with protected characteristics, even when those characteristics are not in the prompt. The labs include prompts in this domain. No bias testing has been done on the specific prompts in this repo. |
| Unsuitable financial advice | A model can produce fluent, confident text about investment products, insurance, or credit that is factually wrong or unsuitable for a specific customer. Every lab in this area labels output as a draft requiring human review. |
| False negatives in AML and fraud triage | A model-assisted triage tool may miss alerts that a rule-based system would catch, particularly for novel patterns. The labs treat model output as a first-pass filter, not a final decision. |
| Hallucinated regulatory citations | Claude can cite regulations, directives, or supervisory guidance that do not exist or that it has mischaracterised. Every lab that involves regulatory text requires the learner to verify citations against a primary source. |
| PII leakage into prompts and logs | Customer data pasted into a prompt is sent to the model endpoint and may appear in logs. The repo uses synthetic data only. The `redact_pii` helper in `src/fsi_workshop/guardrails.py` is a starting point, not a guarantee. |
| Over-reliance by staff | Staff who use a model-assisted tool repeatedly may reduce their independent judgement and accept model output without scrutiny. This is a training and process risk, not a code risk. Labs include explicit "why this can be wrong" sections. |
| Prompt injection from customer-supplied text | Free-text fields such as complaint narratives, transaction descriptions, or customer messages may contain instructions intended to manipulate the model. The `detect_injection` helper in `src/fsi_workshop/guardrails.py` demonstrates one detection approach. Notebooks 26-29 include a prompt-injection exercise. |

---

## Mitigations implemented in this repo

| Mitigation | Where |
|-----------|-------|
| Synthetic data only - no real customer data | `src/fsi_workshop/generate_data.py` |
| PII detection and redaction helpers | `src/fsi_workshop/guardrails.py` - `detect_pii`, `redact_pii` |
| Prompt-injection detection | `src/fsi_workshop/guardrails.py` - `detect_injection` |
| Groundedness checking against retrieved sources | `src/fsi_workshop/guardrails.py` - `check_groundedness` |
| Refusal detection | `src/fsi_workshop/guardrails.py` - `is_refusal` |
| Maker-checker approval ledger | `src/fsi_workshop/approvals.py` |
| Per-request and per-session budget guard | `src/fsi_workshop/budget.py` |
| Read-only tools by default in tool-use labs | Enforced in notebooks 22-25 and the agent labs that follow |
| No autonomous write actions | All write paths require ledger approval |

---

## Workshop control boundaries

Be explicit with stakeholders about what is absent.

- **No built-in content filtering for direct Claude model calls.** Microsoft documents that Claude
  models do not receive built-in content filtering at deployment time. Foundry separately supports
  preview guardrails for hosted agents; those policies screen hosted-agent input and output when
  explicitly attached. The reference hosted agents do not attach one. Direct model calls therefore
  use the application-layer checks demonstrated in notebooks 26-29.

- **No bias testing suite.** The labs include prompts that touch credit and underwriting scenarios. No systematic bias evaluation has been run against the specific prompts and model versions in this repo. This is a known gap.

- **No regulatory sign-off.** Nothing in this repo constitutes approval for use in a regulated context. SR 26-2 (which superseded SR 11-7 on 2026-04-17) expects a formal model risk management process that this repo does not provide. Whether and how the EBA Guidelines on internal governance, DORA or equivalent frameworks apply to your use is a question for your counsel; take it to them before any regulated use.

- **No model risk management documentation.** A PoC that proceeds toward production use requires model risk management artefacts. This repo does not generate them.

REJECTED: relying on model-layer guardrails alone (i.e. trusting Claude's refusal training to prevent harmful outputs), because model-layer controls are probabilistic and can be bypassed. Application-layer checks are added on top, not instead. Neither layer is a guarantee.

---

## Record-keeping and human oversight for production-bound work

Anyone taking this beyond a PoC should consider the following. This is not a complete list.

- All model invocations that inform a consequential decision should be logged with sufficient detail to reconstruct the input, the output, and the human decision that followed.
- The approval ledger in this repo is a session-scoped in-memory structure. A production-bound system needs a persistent, auditable ledger integrated with the organisation's record-keeping systems.
- Human reviewers need training on the limitations of the model and on how to recognise common failure modes (hallucination, over-confidence, demographic pattern leakage).
- Model versions should be pinned and change-managed. A model update can change behaviour in ways that invalidate previous validation.
- The compatibility matrix for this workshop tracks Foundry platform behaviour, not model behaviour. Model behaviour changes are a separate concern.
