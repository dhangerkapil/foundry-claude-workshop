# 04 - Structured outputs

**Lab:** [Notebooks 10-13 - Structured outputs](../03-structured-outputs/README.md)
**Read first:** [02 - The Messages API](02-messages-api.md)

The moment Claude's output feeds another system rather than a human, prose becomes a liability.
You need JSON that matches a schema every time, not JSON that matches a schema most of the time
and occasionally arrives wrapped in a markdown fence with an apology in front of it.

This is a small area - three capabilities - but one of them is a hard incompatibility that will
change your design, so it is worth reading in full.

---

## Structured outputs

Structured outputs are **GA on both hosting types**. Three independent sources agree: Anthropic's
feature matrix lists it for Foundry unlabelled, the structured-outputs page names Microsoft
Foundry under Platforms with a caveat only for Bedrock, and it is absent from both Foundry
exclusion lists.

```python
message = client.messages.create(
    model=DEPLOYMENT,
    max_tokens=2048,
    output_config={"format": {"type": "json_schema", "schema": KYC_SCHEMA}},
    messages=[{"role": "user", "content": onboarding_pack}],
)
```

**The parameter moved.** It used to be `output_format`; it is now `output_config.format`. The
`structured-outputs-2025-11-13` beta header is **no longer required**. Python SDK v1.0 and later
raises `TypeError` on the old keyword argument, so this is a loud failure rather than a silent
one - which is the good case.

One asymmetry worth knowing: **Hosted on Azure additionally still accepts the legacy
`output_format` parameter.** Do not rely on that. Write `output_config.format` and your code
works on both hosting types.

---

## Strict tool use

The other path to schema conformance is `strict: true` on a tool definition, which validates
tool names and inputs. Use it when the structure you want is *an argument to an action* rather
than *the response itself*.

`strict` is accepted on all tools **except** `mcp_toolset`, `computer_toolset_20260801` and
`browser_toolset_20260801`. The latter two are unavailable on Foundry anyway.

A caveat worth stating to a customer: `strict` validates **shape, not meaning**. It guarantees
you get a string where you asked for a string. It does not guarantee the string is a valid LEI,
that the risk rating follows your policy, or that the counterparty exists. Business-semantic
validation stays in your code. Presenting strict mode as "the model now can't get it wrong" is
overselling it, and a risk reviewer will find the gap.

---

## The incompatibility that changes your design

**Structured outputs and citations are mutually exclusive. Enabling both returns a 400.**

The reason is structural rather than arbitrary: citations work by interleaving citation blocks
with text, and that directly conflicts with a strict JSON schema constraint. Prefilling is
incompatible with JSON outputs for the same reason.

This matters because "extract these fields from the document, and show me where each one came
from" is an archetypal regulated extraction requirement. KYC, claims handling, credit analysis,
regulatory reporting - all of them want structure and provenance together, and the API will not
give you both in one call.

### The two-pass pattern

The workshop teaches **cite, then structure**:

1. **Pass 1 - cite.** Ask Claude to answer with citations enabled, unstructured. You get text
   with citation blocks pointing at spans in the source document.
2. **Pass 2 - structure.** Feed that cited output into a second call with
   `output_config.format`, producing schema-valid JSON that carries the citation references as
   ordinary fields.

You pay for two calls. In exchange you get provenance you can put in front of an auditor. For
document-heavy extraction that is almost always the right trade, and notebooks 14-17 build it
end to end.

REJECTED: asking for JSON in the prompt and parsing it yourself while citations are enabled.
It works until it does not, the failures are silent and content-dependent, and you have
replaced a platform guarantee with a regex.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**3 tracked capabilities in this area.**

On Hosted on Azure: 2 native, 1 missing.

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `strict-tool-use` | Native | Native | core<br>(taught in the main path) | strict: true validates tool names and inputs; unavailable on selected toolsets |
| `structured-outputs` | Native | Native | core<br>(taught in the main path) | **Azure:** GA. Additionally accepts the legacy output_format parameter. **Anthropic:** GA. Current parameter is output_config.format. |
| `structured-outputs-with-citations` | Missing | Missing | core<br>(taught in the main path) | mutually exclusive; returns 400 |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

Notebooks 10-13 extract a **KYC onboarding record**: legal entity details, beneficial ownership,
jurisdiction, sanctions-screening flags, a computed risk rating.

It is a good teaching case because the schema is genuinely non-trivial - nested objects,
enums, optional fields, an array of beneficial owners each with their own percentage - and
because the downstream consumer is a real system with a real contract. Nobody reads a KYC
record; a case-management platform ingests it.

The deliverable is a **schema-valid customer-risk record**, produced repeatably. The lab also
makes you write the negative test: what happens when the source document simply does not
contain a required field. A schema forces the model to emit *something*, and "something" for a
missing beneficial owner is an invented one. Getting Claude to say "not present" rather than
hallucinating a plausible name is the actual hard part of structured extraction in consequential workflows, and no
schema feature solves it for you.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Structured outputs** - 110 min, 4 notebook(s). Example scenario: KYC onboarding extraction.

| Notebook | What it covers |
| --- | --- |
| [`10-json-from-prompt.ipynb`](../03-structured-outputs/10-json-from-prompt.ipynb) | JSON from a prompt contract |
| [`11-tool-schema-enforcement.ipynb`](../03-structured-outputs/11-tool-schema-enforcement.ipynb) | Tool schema enforcement for KYC extraction |
| [`12-enums-and-validation.ipynb`](../03-structured-outputs/12-enums-and-validation.ipynb) | Enums, required fields and one validation retry |
| [`13-batch-extraction.ipynb`](../03-structured-outputs/13-batch-extraction.ipynb) | Batch KYC extraction with a budget guard |

**Total: 4 notebook(s), about 110 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `small` (resolves to `claude-haiku-5-5` in the reference environment) |
| Default quota | 40 RPM, 40,000 ITPM and 8,000 OTPM per model and version (the 5.x pay-as-you-go default); preflight reads your deployment's own values |
| Batch guard in notebook 13 | `BudgetGuard(max_usd=0.074, max_requests=len(rows))` |
| Measured batch spend (earlier line-up) | approximately $0.0655 over 10 completed requests on `claude-sonnet-5` |
| Measured batch tokens (earlier line-up) | 14,690 input tokens and 3,614 output tokens |
| Measured batch stop point (earlier line-up) | stopped before record 11 when projected spend exceeded the $0.07 printed ceiling |

The measured rows are from 2026-08-30, when the `small` role resolved to `claude-sonnet-5`. They have not been re-measured on Haiku 5.5; they are re-measured in T24 (earlier line-up; live run pending), tracked in [the notebooks 01-36 plan](probes/notebooks-01-36-plan.md). At Haiku 5.5 list prices the same token counts would cost about $0.0033, so the batch is unlikely to reach the ceiling, though Haiku token counts will differ. Notebooks 10, 11 and 12 printed latencies and stop reasons, but did not print token counts or total cost. Do not quote an all-lab cost from these outputs.

Microsoft documents that Foundry converts token usage using Anthropic's published per-model rates before CCU billing (USD 0.01 per CCU, MACC-eligible). The Haiku 5.5 estimate uses $0.10 per million input tokens and $0.50 per million output tokens, up to 100K prompt tokens, from `config/models.example.yaml` (prices checked 2026-12-14). Private-offer discounts, currency conversion and tax are customer-specific.

Notebook 13 is a bounded synchronous loop because the Message Batches API is not available for Claude on Microsoft Foundry. There is no 50% batch discount here.

### Data classification

Synthetic throughout. `kyc_onboarding.jsonl` contains fictional customers, fictional application ids and fictional onboarding narratives. Do not paste real KYC files, sanctions alerts, passport details, proof-of-address documents or customer correspondence into a shared workshop resource.

The `expected` object is an answer key. Treat it as evaluation data, not prompt context.

### Minimum live path and safe stop point

If time is short, run notebooks 11 and 12. They show the two essential lessons: use a schema boundary, then admit that schema-valid does not mean business-correct.

Safe stop point is after notebook 12. Notebook 13 is useful for operators and facilitators, but it can be run as a demonstration if quota is tight.

If Haiku 5.5 quota is exhausted, run with the `sonnet` role (its own quota pool) only if the facilitator has approved the higher list-price model; the `opus` role costs more again.

### Knowledge check

1. Why did notebook 10 fail even though the prompt asked for JSON?
2. What content block type does notebook 11 use as the structured output boundary?
3. Why is `risk_rating="severe"` rejected?
4. What did notebook 12 prove about schema-valid output and analyst-labelled correctness?
5. Why is the batch budget guard part of the design rather than a convenience?

Answer to 4: schema-valid output can still be the wrong business decision. It is acceptable to a parser, not automatically acceptable to a queue owner.

### Stretch challenge

Adapt the extractor to the retail complaints dataset. Use `data/synthetic/complaints.jsonl`, build a complaint triage schema with `category`, `severity`, `regulatory_flags` and `requires_human_review`, and remember that `expected` is a nested dictionary. There is no top-level `expected_category` key.

Then compare the batch pass rate for KYC and complaints under the same budget ceiling. State which failures are schema failures and which are label disagreements.

### Accessibility notes

- Results use words such as `PASS`, `FAIL`, `YES` and `NO`; they do not depend on colour.
- The batch prints one line per record, so it is readable in a terminal and screen reader.
- Do not ask learners to compare JSON by sight at speed. Point them to the validator errors and analyst-label comparison.
- When presenting notebook 12, read the expected and model risk ratings aloud.

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with
source URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Next:** [05 - Documents, vision and citations](05-documents-and-citations.md)
