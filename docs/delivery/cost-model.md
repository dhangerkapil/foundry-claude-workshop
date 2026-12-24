# Cost model

The payment challenge, board, report, Python reference exercise and assessment dry run make no billable model calls. Full setup preflight can incur a charge. For a live session, price the labs you select from [01–62](../facilitator/README.md#pick-a-route) and the supporting services separately.

## Cost per case without Azure

Ask FinOps to open [synthetic D08](../../data/synthetic/agent_estate_cost.jsonl) and find AGT-001. For November 2026, divide its USD 29.03 model cost by 3,930 complaints. Rounded to four decimal places, that is **USD 0.0074 per complaint**. If the same spend covered half as many cases, the unit cost would double. Keep the period, case definition and included meters with the number.

[Lab 60](../../17-operate-and-cost/60-claude-router-cost-per-case.ipynb) separates this fictional usage from a direct model call. A direct response proves neither router availability nor case resolution. In [62](../../18-capstone/62-front-door-to-examiner.ipynb) compare the estate figure with the draft requests for this run. Record missing usage separately and give the sponsor an owner and a review date on OPS-002. Keep actual usage, identifiers and receipts private.

For a separate worked example, compare the [24 December rehearsal's measured tokens and unresolved holds](customer-rehearsal.md#usage-and-reserved-holds) with the historical session examples below. Do not combine the two runs or assume that an unreported charge is zero.

## Planning by session

These are **historical examples** from the [16–17 December 2026 receipt table](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts). Each subtotal sums one selected attempt per listed lab at the recorded source revisions. They exclude setup and additional service meters. They do not establish a current live result, spending limit or invoice.

| Route | Labs | Recorded subtotal in USD | What to check |
| --- | --- | ---: | --- |
| A | 02, 16, 18 | 0.0016019 for 02 and 16 only | 18 usage unknown. Keep its 0.0008121 reservation separate. |
| B | 22, 24, 38, 41 | 0.0056807 | Include Toolbox, sandbox and search costs separately. |
| C | 30, 36, 46 | 0.1853531 | 36 includes SDK-reported cost. Add active hosted compute. |
| D | 53, 57 | 0.1413484 | Include the judge in 53 and check telemetry charges separately. |
| E | 60, 62 | 0.0019839 | Keep D08 scenario spend out of the run total. |

Multiply per-learner work by the number of independent runs. Count a shared demo once. For example, twelve individual runs at the historical B subtotal would be USD 0.0681684 before extra meters. Add setup, separate demos, unresolved reservations and approved contingencies explicitly. Never turn missing usage into a zero.

- [Lab 22](../facilitator/run-sheets/22-client-tools.md) reserves up to ten sampling passes of the tool-search input and one output cap. This is an assumption the SDK cannot enforce. Stop and record the outcome if more passes are reported.
- [Validation for 30–62](../../WORKSHOP-VALIDATION-REPORT.md#cost-and-capacity) used limits in code and checked usage after each turn, without metering every send in advance. Agent SDK sessions had turn limits and a USD 0.12 cap. Preserve unknown reservations after failures. A 429 alone cannot tell you what was billed.
- In 30, Opus 5.5 cost about USD 0.076068 cold and USD 0.004407 warm. Twelve learners with one cold and five warm sessions each would cost about USD 1.18 for that example alone. Budget another cold start when the prefix changes or expires. Use the [capacity plan](../facilitator/README.md#capacity-planning) to stagger starts.
- Check [cleanup and retention](cleanup.md). Include existing Search capacity, tool sessions, active hosted CPU and memory through the idle timeout, audio, storage and log ingestion where applicable. Reconcile with Cost Management under your contract.

## Notebook 39 basic setup

The separate East US 2 basic project reuses the workshop's existing
pay-per-token Sonnet 5.5 deployment. It adds no provisioned inference
capacity, hosted compute or customer-managed storage. No additional fixed
hourly charge was identified. Check current service pricing and any optional
private networking or diagnostic charges for your deployment.

On 18 December 2026, two credit-draft calls used 4,697 input and 674 output
tokens with no cache usage. At USD 2 and USD 10 per million respectively,
the estimate is USD 0.016134. The draft failed validation before SAR inference.
Keep the USD 0.25 planning allowance separate from that partial measurement.
See [retirement steps](cleanup.md#notebook-39-basic-project).

## Verified rate table

Sources: [Anthropic model pricing](https://platform.claude.com/docs/en/about-claude/pricing)
and [Microsoft Foundry CCU billing](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models-billing).

Anthropic list prices for the Claude 5.5 line-up, checked 2026-12-14 (upgrade research §4.1).
The same values are in [`config/models.example.yaml`](../../config/models.example.yaml), which
the budget guard and `estimate_usd` read.

| Model (workshop role) | Input per Mtok | Output per Mtok | Cache write (5 min TTL) | Cache read |
|-------|---------------|----------------|------------------------|-----------|
| Claude Haiku 5.5 (`small`), prompts up to 100K tokens | $0.10 | $0.50 | $0.125 | $0.01 |
| Claude Haiku 5.5 (`small`), prompts over 100K tokens | $0.50 | $2.50 | $0.625 | $0.05 |
| Claude Sonnet 5.5 (`sonnet`) | $2.00 | $10.00 | $2.50 | $0.10 |
| Claude Opus 5.5 (`opus`) | $4.00 | $20.00 | $5.00 | $0.20 |

A cache write costs 1.25x the input price. A cache read costs 0.05x input on Opus and Sonnet 5.5,
and 0.1x on Haiku 5.5.

**The Haiku 5.5 long-context tier applies to the whole request.** The 100K threshold counts
all prompt tokens (input, cache reads and cache writes). Above it, every token in that request,
cached tokens included, is billed at the long-context rates. Config loading refuses a threshold
without its long-context rates, so an estimate never falls back to the cheaper tier.

**Three pricing qualifications apply whenever these figures are cited:**

1. **Foundry invoices through Claude Consumption Units (CCU).** Microsoft documents that token
   usage is converted using Anthropic's published per-model rates, after contractual discounts,
   and then billed at a fixed **$0.01 per CCU** through Azure Marketplace. CCU is metered in
   arrears and is **MACC-eligible**. Private-offer discounts, currency conversion and tax can
   change the invoice total. Use the customer's current Marketplace terms for a
   customer-specific quote.

2. **Data Zone Standard deployments cost 10% more.** A US Data Zone deployment keeps data in
   the zone at a 1.1x price. The table above is Global Standard.

3. **Measure token counts on the selected 5.5 deployment.** All three workshop
   models use the newer tokenizer. Earlier-generation counts are not current
   usage evidence, and a fixed percentage uplift is not a substitute for
   `count_tokens` on the model and prompt you will call.

There is no Batch API on Foundry, so the 50% batch discount on the direct Claude API does not
apply. Any comparison against direct Claude API pricing must say so.

---

## Estimating a model request

For each request multiply uncached input, cache writes, cache reads and output by their respective rates above. Sum and divide by one million. Use the matching write duration, include thinking in reported output once and count each tool turn. Reconcile with actual usage from the SDK, response or service logs.

For ten Sonnet 5.5 calls with an identical 2,000-token prefix, that prefix costs USD 0.040 without caching. One five-minute write plus nine reads costs USD 0.0068 if all nine hit. That excludes changing inputs and outputs. Put stable content first and inspect usage. [Lab 20](../../WORKSHOP-VALIDATION-REPORT.md#cost-and-capacity) recorded a read of 1,675 tokens and a new write after a one-character edit. Its one-hour request read an existing entry, so it provides no one-hour write price.

## Additional service meters

[Code Interpreter](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/code-interpreter) sessions and web search in 34 have separate charges. In 36 the facilitator prepares two hosted agents in advance. [Hosted agent compute](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents#platform-details) depends on region, CPU, memory and active time, including the warm interval. Check the configured idle timeout and actual session duration. Registered versions can remain after compute is deprovisioned.
