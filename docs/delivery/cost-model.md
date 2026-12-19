# Cost model

This document provides a cost-planning model for running the workshop. It combines current
published pricing with measured workshop usage; it is not an invoice forecast.

---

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

## Prompt caching: how it works and its limits

Prompt caching stores a prefix of the input prompt server-side for a 5-minute TTL by default; a 1-hour TTL is also available at a higher write price. Repeated requests that share the same prefix pay the cache-read rate instead of the full input rate. Foundry has no cache diagnostics, so the `usage` fields are the only evidence of a hit.

The minimum cacheable prefix is **512 tokens** on all three 5.5 models (Opus, Sonnet and Haiku 5.5).

Consequence: short system prompts cannot be cached. A system prompt of 200 tokens costs the full input rate on every call, even if it is identical across calls, and returns no error. To benefit from caching in a high-volume scenario (e.g. a long policy document prepended to every question), the shared prefix must be at least 512 tokens and must appear at the beginning of the prompt.

Cache economics on Sonnet 5.5:

- Cache write is $2.50/Mtok vs $2.00/Mtok for a fresh input write. The first write costs 25% more than a normal input.
- Cache read is $0.10/Mtok vs $2.00/Mtok for a fresh input. A cache hit costs 5% of a normal input.
- Break-even: the write premium is $2.50 - $2.00 = **$0.50/Mtok**, and each read saves $2.00 - $0.10 = **$1.90/Mtok**. So 0.50 / 1.90 = **0.26 reads**. Caching is already ahead on the *first* read of the cached prefix. The write premium is small; the read saving is 3.8x larger than it.
- For a system prompt of 2,000 tokens read 10 times: without cache = 10 x 2,000 x $2/Mtok = $0.040; with cache = (1 x 2,000 x $2.50/Mtok) + (9 x 2,000 x $0.10/Mtok) = $0.005 + $0.0018 = $0.0068. Saving: $0.033 on 10 calls at that prompt size.

On Haiku 5.5 the ratios are similar (write 1.25x, read 0.1x): the premium is $0.025/Mtok and each read saves $0.09/Mtok, so caching is ahead after 0.28 reads. The absolute amounts are a twentieth of Sonnet's.

---

## Measurements on 16 and 17 December 2026

Use the [run-by-run costs](../../WORKSHOP-VALIDATION-REPORT.md#cost-and-capacity)
to plan individual demos. The half-day and class estimates below use the
historical workload. The December comparison used a different prompt and
batch shape, so it cannot establish the price of that exact workload.

| Exercise | Measured path | Estimated USD |
| --- | --- | ---: |
| 05, Haiku 5.5 | Ten synthetic complaints across two prompts, 3,831 input and 1,213 output tokens | 0.0009896 |
| 20, Haiku 5.5 | Four cache requests, including the unchanged prefix and the one-character edit | 0.0008260 |
| 30, Opus 5.5 | One cold and one warm Agent SDK session, 14,996 tokens written then read | 0.0804752 |
| 34, Sonnet 5.5 | Four agent runs, 18,561 input and 948 output tokens | 0.0466020 |

## Historical measured anchor (2026-08-30)

A 10-complaint triage batch on `claude-sonnet-5`, run against the reference environment on 2026-08-30, on the earlier Opus 5 / Sonnet 5 line-up:

- Input tokens: 2,897
- Output tokens: 1,821
- Total cost at the Sonnet 5 list price ($2 / $10): **$0.024**
- Per-complaint cost: **$0.0024**

Re-priced at 5.5 list prices, the same token counts cost **$0.024** on Sonnet 5.5 (same $2 / $10 rates) and about **$0.0012** on Haiku 5.5, the `small` role the notebooks now use.

This is the anchor for all estimates below. It uses `data/synthetic/complaints.jsonl`, the dataset notebooks 02-05 classify. It does not include retries or failed calls.

---

## Per-learner estimate for a half-day (the golden path)

**Scope: the golden path only - roughly notebooks 01-13 and 22-25 of 36, which is 5 of the 24 catalog modules.** It does **not** cost the documents and citations notebooks (14-17), model behaviour (18-21), safety and evaluation (26-29), the Claude Agent SDK (30-33) or Foundry Agent Service (34-36). The Agent SDK notebooks in particular cost roughly an order of magnitude more per session - see the Agent SDK section below and the capacity arithmetic in [the facilitator guide](../facilitator/README.md). Do not present this table as the cost of the whole workshop.

This is a rough estimate based on the measured anchor and the module structures. Each module adds token consumption on top.

| Module | Typical input tokens | Typical output tokens | Estimated cost (Haiku 5.5, `small`) | Estimated cost (Sonnet 5.5) |
|-----|--------------------|-----------------------|------------------|------------------|
| `00-setup`: preflight and environment | ~500 | ~200 | ~$0.0002 | ~$0.003 |
| Notebooks 02-05: basic API calls and negative tests | ~800 | ~400 | ~$0.0003 | ~$0.006 |
| Notebooks 06-09: prompt engineering (3-4 prompt variants) | ~3,000 | ~1,800 | ~$0.0012 | ~$0.024 |
| Notebooks 22-25: tool use over card-fraud alerts | ~2,897 | ~1,821 | ~$0.0012 | ~$0.024 |
| Notebooks 10-13: structured outputs (KYC onboarding extraction) | ~2,500 | ~2,000 | ~$0.0013 | ~$0.025 |
| **Total estimate per learner** | **~9,700** | **~6,200** | **~$0.004** | **~$0.082** |

Assumptions:

- The token counts come from the earlier Sonnet 5 line-up (2026-08-30) and are priced here at 5.5 list prices. The notebooks use the `small` role (Haiku 5.5); the Sonnet 5.5 column is the cost if a facilitator switches them to the `sonnet` role.
- All prompts stay under Haiku 5.5's 100K-token long-context threshold.
- No retries, no re-runs.
- No prompt caching, **except in notebook 07**, which is a cache-ordering lab and deliberately writes and reads a cached prefix. Its cache write is a small premium on a single call, so it does not move this total materially - but the assumption is not "nothing in the golden path caches".
- One clean run per notebook.
- The tool-use anchor is exact; others are estimates based on module structure.

A learner who re-runs cells, explores stretch challenges, or debugs failures will spend more. Double the estimate as a planning ceiling: **~$0.008 per learner per delivery on Haiku 5.5, or ~$0.16 on Sonnet 5.5**, subject to the customer-specific Marketplace terms described above.

---

## Per-class estimates

Using the per-learner base estimate (one clean run) and twice that as the planning ceiling (retries and exploration included):

| Class size | Haiku 5.5 base | Haiku 5.5 ceiling | Sonnet 5.5 base | Sonnet 5.5 ceiling |
|-----------|--------------|-----------------|--------------|-----------------|
| 7 learners | ~$0.03 | ~$0.06 | ~$0.57 | ~$1.12 |
| 12 learners | ~$0.05 | ~$0.10 | ~$0.98 | ~$1.97 |
| 20 learners | ~$0.08 | ~$0.16 | ~$1.64 | ~$3.28 |

For the golden path, these figures are small enough that cost is not a meaningful delivery risk, and the binding risk is tokens per minute rather than dollars. That conclusion does **not** extend to the Agent SDK notebooks (30-33): a single cold Agent SDK session on Opus 5 measured $0.1123 (2026-08-30, earlier line-up), so twelve learners with one cold start plus five warm calls each is about $2.00 for that segment alone - more than the entire golden path for the same class. If your agenda includes 30-33 or 34-36, cost them separately. See the facilitator guide for the capacity arithmetic.

---

## Haiku 5.5 versus Sonnet 5.5

Earlier deliveries had no Haiku deployment and ran the `small` role on Sonnet. With Haiku 5.5
deployed, the `small` role resolves to `claude-haiku-5-5`, and high-volume steps run on it.

At list price (checked 2026-12-14), Sonnet 5.5 is **20x the cost of Haiku 5.5** for the same
token count ($2 / $10 against $0.10 / $0.50 per Mtok), and Opus 5.5 is 40x. All three use the
same tokenizer, so there is no tokenizer correction between them.

One exception narrows the gap: above 100K prompt tokens, Haiku 5.5 moves to its long-context
rates ($0.50 / $2.50) for the whole request, which is 4x cheaper than Sonnet 5.5 rather than 20x.

For the workshop half-day, the role choice is not material either way (the estimates are under
$0.20 per learner). For a high-volume workload carrying real customer traffic, it is a meaningful
input to the routing decision. Measure quality on the cheaper model before you pay for the
dearer one.

---

## Historical prompt-caching measurements (2026-08-30)

The table records the earlier `claude-sonnet-5` deployment on 30 August 2026
with a 4,890-character document. In [notebook 20 on 16 December](../../WORKSHOP-VALIDATION-REPORT.md#cost-and-capacity),
Haiku 5.5 also wrote and read 1,675 tokens. The one-hour request read an
existing entry. The run did not measure the cost of a one-hour write.

| Call | `cache_creation` | `cache_read` | Latency |
|------|-----------------:|-------------:|--------:|
| 1 - stable content first | 1,675 | 0 | 2,966 ms |
| 2 - same prefix again | 0 | **1,675** | 1,463 ms |
| 3 - `ttl: "1h"` requested | 0 | 1,675 | 36,120 ms |
| 4 - one character changed in the prefix | 1,677 | **0** | 1,555 ms |

Four things follow, and only the first is the one people expect.

1. **Caching works on Hosted on Azure.** Call 2 read the full 1,675-token
   prefix. Measured saving on that one call versus full-price input: $0.003015
   at the Sonnet 5 cache-read price of $0.20/Mtok.
2. **A one-character change destroys the cache.** Call 4 wrote a fresh prefix
   and read nothing. There is no partial match.
3. **One-hour TTL is accepted.** The `ttl: "1h"` request returned 200 and still
   read the cache.
4. **Ordering is the whole game, and getting it wrong is worse than not
   caching.** Measured separately in notebook `07-cache-ordering`: putting the volatile question
   *before* the cached document produced `cache_write 1,706` then
   `cache_write 1,698` and **never a read**. That configuration pays the
   cache-write premium on every single call and receives nothing. Sending no
   `cache_control` at all would have been cheaper.

Point 4 is the one to put in front of an architect. Prompt caching is not a flag
you turn on; it is a constraint on how you order a request, and a design that
prepends a timestamp, request id or user name to an otherwise stable block has
silently opted into the expensive path.

---

## Claude Agent SDK cost accounting

Every estimate above assumes a Messages API request. The Claude Agent SDK is a
different cost regime, and the gap between a cold session and a warm one is
larger than most of the numbers above.

### Historical Agent SDK measurements (2026-08-30)

All figures below were read out of executed notebooks in `.artifacts/executed/`
on the earlier Opus 5 / Sonnet 5 line-up (2026-08-30), not estimated. For December results, see the validation report. At the
time the Agent SDK labs ran on **`claude-opus-5`** because a cold session did not
fit inside the then Sonnet deployment's TPM ceiling; the one Sonnet row is the
original probe, kept because it is the only cold Sonnet measurement taken.

| Scenario | Deployment | Uncached input | Cache write | Cache read | Output | Cost |
|----------|-----------|---------------:|------------:|-----------:|-------:|-----:|
| Messages API, one short question | sonnet-5 | ~300 | 0 | 0 | ~100 | ~$0.001 |
| Agent SDK, **cold**, `allowed_tools=[]` | sonnet-5 | 2,452 | 29,877 | 0 | 38 | $0.0800 |
| Agent SDK, **cold**, `allowed_tools=[]` | opus-5 | 2 | 17,742 | 0 | 58 | **$0.1123** |
| Agent SDK, **warm**, same working directory | opus-5 | 2 | 0 | 17,742 | 47 | **$0.0101** |
| Agent SDK + custom tools + MCP, streaming client | opus-5 | 6 | 3,324 | 51,001 | 214 | $0.0517 |
| Agent SDK, permissions and hooks | opus-5 | 4 | 1,591 | 1,142 | 238 | $0.0165 |
| Agent SDK, sessions, subagents and filesystem skills | opus-5 | 2 | 1,027 | 15,184 | 45 | $0.0151 |

### Historical cold and warm session comparison (2026-08-30)

Agent SDK cost must be separated into cold and warm sessions. The tens of
thousands of tokens on a cold start are almost entirely a *cache write*. On the
next session in the same working directory the same harness arrives as a
*cache read*: 17,742 read tokens for $0.0101, about **11x cheaper** than the
$0.1123 cold start on the same deployment.

Note also that the Opus cold start costs **more** than the Sonnet one despite
sending **fewer** tokens - 17,742 against 29,877 - because Opus 5 was $5/$25 per
million against Sonnet 5's $2/$10. (Opus 5.5 is $4/$20 and its cache read is
cheaper, so the same token counts would cost less on 5.5.) Harness size and harness cost are different
questions, and the harness size varies with SDK configuration, so treat any
single cold number as an order of magnitude rather than a constant.

Two consequences, pointing in opposite directions:

- **Cost is far better than the cold number suggests.** A learner who runs ten
  Agent SDK cells in a lab pays roughly $0.11 once and $0.01 nine times - about
  $0.20, not $1.12.
- **Warm-session ITPM pressure is much lower.** Microsoft documents that only
  uncached input counts toward ITPM; cache reads do not. Under that rule, a warm Agent
  SDK session contributes **2 uncached input tokens** rather than 17,744 to
  ITPM under Microsoft's documented quota accounting. This is a documented
  platform rule; the workshop measurements validate token usage, not a 429
  boundary test. Each invocation still consumes RPM, and generated tokens count
  toward the separate OTPM limit.

### High-cost paths

- **The cold start is real** and every learner hits it first. A room of twelve
  starting simultaneously is twelve cache writes, and a cache write *is*
  uncached input.
- **The cache is ephemeral and short.** Every measured run reported
  `ephemeral_5m_input_tokens` and none reported `ephemeral_1h`. A room that
  breaks for coffee comes back cold. Budget a cold start per learner per lab
  segment, not per day.
- **Cross-learner cache reuse is excluded from capacity assumptions.** The
  measurements cover one identity in one working directory, so class planning
  assigns each learner a cold start.
- **The break-even is real work per session.** Asking the Agent SDK a question
  is an expensive way to ask a question. Giving it a multi-step task with file
  access is what the overhead buys.

Budget Agent SDK labs separately: one cold start plus N warm calls, rather than
N times any single figure.

---

## Foundry server-side tools have separate meters

Notebook 34 invokes Code Interpreter and web search. Their costs are not included
in the Claude token arithmetic above.

- [Code Interpreter](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/code-interpreter)
  has an additional session charge beyond model tokens. Microsoft documents each
  session as active by default for one hour with a 30-minute idle timeout.
  Concurrent conversations create separate sessions.
- Web search has tool-specific pricing in addition to model tokens. Use the
  current Foundry pricing linked from the compatibility matrix rather than
  copying a workshop-era number.
- Azure AI Search used by notebook 35 is an existing service with its own
  provisioned cost. This workshop does not attribute a fraction of that service
  bill to one Toolbox call.

REJECTED: reporting notebook 34 as token-only, because a successful Code
Interpreter run proves a separately metered session was created.

---

## Hosted-agent compute is separate from the token estimate

Prompt-agent, Toolbox, and Skill definitions are control-plane records. A hosted
agent adds a managed-container meter when a session is active. The facilitator
deploys two for notebook 36 (`fsi-hosted-analyst` and
`fsi-hosted-agent-sdk`).

A hosted agent runs your container in a Foundry-managed sandbox. That sandbox stays
warm after a request and goes idle on a timeout - documented as configurable between
5 and 60 minutes, default 15. You are billed for the sandbox while it is warm, not
only while it is answering. So a lab that makes six calls spread over an hour does
not pay for six requests; it pays for a sandbox that never got cold.

This estimate excludes the active-session unit price because hosted-agent
pricing depends on region and the `cpu`/`memory` shape (`"1"` / `"2Gi"` here).
Microsoft documents this managed-hosting meter as CPU and memory consumption
during active sessions; model and tool charges remain separate workload costs.
See [Hosted agents - platform details](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents#platform-details)
and verify the linked pricing page for the delivery region.

Documented scope and delivery evidence:

| Property | Status |
|---|---|
| Sandbox stays warm after a request | Documented, and consistent with observed cold-start latency on the first call after a gap |
| Idle timeout 5-60 min, default 15 | Documented by Microsoft Learn |
| Two hosted agents available to notebook 36 | Measured - two separate agents, each with its own identity |
| Compute after the idle timeout | None while the agent is not serving requests, per Microsoft Learn |
| Active-session rate | Region- and shape-specific; obtain the current delivery-region price |
| Meter basis | CPU and memory consumed during active sessions, documented by Microsoft |
| Model tokens during notebook 36 | Billed at the same per-role list rates as every other notebook (the `sonnet` role); the surveillance query is a handful of turns |

The consequence for delivery is a process one, not an indefinite idle bill.
Requests reset the hosted session's idle timer; after the configured timeout
Foundry deprovisions compute. Nothing in the repository deletes registered agent
versions - see [cleanup.md](cleanup.md) - so assign ownership for retention and
project hygiene even though an unused endpoint is not consuming compute.

If a customer needs a number before they approve the lab, invoke a representative
workload, include the full active-session window, and reconcile the meters in Azure
Cost Management after ingestion delay. Do not substitute a figure copied from a
workshop document.

---

## Cost-control levers

Three levers are actually available. Each has a real trade-off.

| Lever | How it works | Real trade-off |
|-------|-------------|---------------|
| Prompt caching | Set a cache breakpoint after a long shared prefix (minimum 512 tokens on all 5.5 models). Repeated calls reuse the cached prefix at $0.10/Mtok instead of $2.00/Mtok on Sonnet 5.5. | The first write costs more than a normal input. Short system prompts cannot be cached. Ordering matters absolutely - see below. |
| `output_config.effort` | Set effort to `"low"` to reduce thinking tokens. Notebook 18 checks every level on the configured 5.5 deployment; preserve its response and usage receipt. Reduces output token count when the task does not require deep reasoning. | Lower effort may reduce output quality. For consequential tasks where accuracy matters (fraud triage, regulatory citation), cutting effort has a direct quality cost. Measure before optimising. |
| Model routing | Route simple, high-volume tasks (classification, extraction) to Haiku 5.5; route harder tasks to Sonnet 5.5 and complex, low-volume tasks (long-form drafting, multi-step reasoning) to Opus 5.5. Reduces average cost per call. | Requires a routing layer in the application. Adds operational complexity. Different models may have inconsistent output schemas even with the same prompt. |

---

## Cost items outside this estimate

| Cost item | Why it matters |
|-----|---------------|
| Retries | A 429 or a transient error causes a retry, which doubles the token cost of that call. At 125% of TPM capacity (see the capacity arithmetic in the facilitator guide), retries are frequent. |
| Failed runs | A call that returns an error before producing output still consumes input tokens. |
| Learners re-running cells | In a workshop, learners re-run cells when they are confused or experimenting. The base estimate assumes one clean run. |
| Tokenizer change | The ~30% token increase from the newer tokenizer is included as a caveat but not built into the estimates above. If you measure your actual prompts with `count_tokens`, use those numbers. |
| Contract pricing and invoice terms | Microsoft documents CCU conversion from Anthropic's published per-model rates ($0.01 per CCU, MACC-eligible). Private-offer discounts, currency conversion and tax are customer-specific and excluded. |
| Data Zone Standard | A US Data Zone deployment costs 10% more than the Global Standard rates used above. |
| Haiku 5.5 long-context tier | A request over 100K prompt tokens is billed entirely at the long-context rates. None of the workshop notebooks is near that size. |
| Claude Agent SDK harness overhead | Excluded entirely from the per-learner figures. See the Agent SDK section above - it is about 100x the Messages API cost per trivial call and must be budgeted separately. |
| Hosted agent warm-session time | Excluded entirely. It is a separate managed-compute meter and includes the configured warm timeout after the final request. See the hosted-agent section above. |
| Output token variance | Output length varies with prompt, model, and `output_config.effort`. The estimates above use measured output for the tool-use notebooks and rough estimates for the others. Actual output may be higher or lower. |
