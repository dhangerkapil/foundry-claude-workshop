# 02 - The Messages API

**Lab:** [Notebooks 02-05 - Messages API](../01-messages-api/README.md)
**Read first:** [01 - Models and hosting](01-models-and-hosting.md)

Every other capability in this workshop is built on one HTTP call. Tool use is a Messages call
with a `tools` array. Structured output is a Messages call with `output_config.format`.
Citations, vision, thinking and caching are all fields on the same request. Learn this shape
once and the rest of the material is variations on it.

---

## What Foundry actually supports

Microsoft Learn lists exactly **two** supported Anthropic APIs for Claude in Foundry:

- `POST /anthropic/v1/messages`
- `POST /anthropic/v1/messages/count_tokens`

That is the whole surface. The Batch API, the Files API, the Admin API, the Compliance API and
the Models API are all unsupported. If you have seen a Claude tutorial that uses any of those,
it does not apply here.

Header: `anthropic-version: 2026-10-21`, the `anthropic` 2.x SDK default. Foundry also accepts
`2023-06-01` for Claude 5.5 Hosted on Azure, and the workshop keeps it as a config fallback
(`foundry.anthropic_version`), off by default. Base URL:
`https://{resource}.services.ai.azure.com/anthropic`.

---

## The request

```python
message = client.messages.create(
    model=DEPLOYMENT,              # your deployment name, not a model alias
    max_tokens=1024,
    system="You are a complaints triage assistant for a retail bank.",
    messages=[
        {"role": "user", "content": "..."},
    ],
)
```

Four things about this are worth pausing on.

**`model` is your deployment name.** Not a model alias or a dated model id. Aliases
resolve to versions that may not exist on your resource. Export the real deployment name and
fail startup if it does not resolve. This is the single most common first-call failure.

**`system` is a separate field, not a message.** It is also the natural cache breakpoint - see
[Prompting and context](03-prompting-and-context.md).

**`max_tokens` is required** and it is a ceiling on output, not a target. Setting it too low is
how you get a truncated JSON object and a confusing parse error, which is why `stop_reason`
matters.

**Conversations are stateless.** There is no server-side chat memory. Multi-turn works by
sending the prior user and assistant turns back in the `messages` array. Your application owns
history trimming, storage, privacy and replay - which in sensitive workloads is a feature, because it means
conversation retention is governed by your own systems rather than a vendor's.

---

## Always switch on `stop_reason`

Treating every HTTP 200 as a final answer is the most common correctness bug in Claude
applications. The response tells you why generation stopped, and several values mean "this is
not the answer you think it is":

| `stop_reason` | Meaning |
| --- | --- |
| `end_turn` | Claude finished normally. |
| `max_tokens` | **Truncated.** The output hit your ceiling. Whatever you are parsing is incomplete. |
| `stop_sequence` | A custom stop sequence fired. `stop_sequence` echoes which one. |
| `tool_use` | Claude wants a tool run. Not an answer - a request. See [Tool use](07-tool-use.md). |
| `pause_turn` | A long-running turn was paused and should be continued. |
| `refusal` | Claude declined on safety grounds. See [Safety and evaluation](08-safety-and-evaluation.md). |

`refusal` deserves special attention because **a refusal is an HTTP 200**. Monitoring built on
error rates or 5xx responses will never see it. For a consequential workload that is a real reliability
gap: your dashboard is green while a fraction of requests are returning nothing usable.
`stop_details.category` tells you which category fired. Input tokens on a refused request are
not billed.

---

## Sampling: the current models reject what tutorials tell you to do

This trips up almost everyone porting older code.

**Sampling parameters are gone on the Claude 5.5 models.** `temperature`, `top_p` and `top_k`
are removed from the `anthropic` 2.x SDK: `messages.create()` has no argument for them, so
passing one raises `TypeError` before any request is sent. A raw HTTPS call that sends one
anyway gets HTTP 400 from Foundry under **both** `anthropic-version` values, with different
messages: "`temperature` is deprecated for this model" under `2023-06-01`, and a schema error
("Extra inputs are not permitted") under `2026-10-21`. Pinning the older version header does
not bring sampling back. A tutorial that opens with `temperature=0` for determinism fails on
every request. Evidence: [probe 1, 2026-12-14](probes/claude-foundry-2026-12-14.md).

Earlier models have different rules. There is no single setting that works across a mixed
fleet, which is why this workshop records `rejects_sampling` per role in central configuration
and notebook 04 ships a negative test that asserts the 400 rather than hoping nobody sets it.

If you want more deterministic behaviour on current models, the lever is
`output_config.effort`, not temperature. See [Model behaviour](06-model-behaviour.md).

---

## Counting tokens, and why the count moved

`POST /anthropic/v1/messages/count_tokens` is free and has its own rate limits. Use it for cost
preflight rather than estimating from character counts.

You have to, because **there are two tokenizer generations live at the same time**. Every Claude 5.5
model uses the newer tokenizer (history: introduced with the 4.7 generation), which produces roughly **30% more tokens for the same text**.
Applied to the Azure-hosted set: the workshop's Opus 5.5, Sonnet 5.5 and Haiku 5.5 roles are all
new-tokenizer; Haiku 4.5 (retiring on Foundry 2027-02-22) is old-tokenizer.

The consequence is concrete. If a workload still mixes an older model with the 5.5 line-up,
a flat +30% correction to your cost model is wrong for part of it. Calibrate a per-model
baseline with a real `count_tokens` call. Notebooks 02-05 do this on the `small` role
(Haiku 5.5).

**Context windows are also model-dependent.** Opus 5.5 has a 1M-token context window and up to
128K output tokens. Read the Sonnet 5.5 and Haiku 5.5 limits from the current Learn model table
rather than assuming they match Opus. Haiku 5.5 has a pricing boundary at 100K prompt tokens:
above it the long-context rates apply to the whole request (see
[the cost model](delivery/cost-model.md)). There is **no 1M beta header any more** - and since
2026-05-01, a Sonnet 4.5 request over 200K that still carries `context-1m-2025-08-07` returns an
error. Delete that header from old code.

---

## Foundry API substitutions

Five unavailable API surfaces in this area require architectural substitutions.

**No rate-limit headers.** Foundry does not return Anthropic's `anthropic-ratelimit-*` headers;
Learn says to use Azure's monitoring tools instead. The danger is that retry logic reading those
headers **degrades silently** - it does not crash, it just stops backing off intelligently. You
must implement explicit exponential backoff. In this workshop that is a required exercise, not
an optional one.

**No server-side fallback.** The `fallbacks` parameter is explicitly unavailable on Foundry,
Bedrock and Google Cloud. Build client-side fallback with SDK middleware. Interestingly,
**fallback credit *is* available on Foundry** (beta header `fallback-credit-2026-07-01`):
echoing the credit token on a manual retry avoids paying the cache-write cost twice. The token
expires five minutes after the refusal.

**No Batch API.** The 50% batch discount does not exist here. Any cost comparison you present
against the direct Claude API must say so, or it is misleading. Teach a client-side concurrency
and queue pattern instead.

**No embeddings.** This is a model-family gap, not a Foundry gap - Anthropic ships no
embeddings model at all. Every RAG design on this stack is therefore a **mixed-model
architecture**: Claude for reasoning, a separately selected Foundry embeddings model for
retrieval. Document that explicitly in any customer design; it surprises people who assume one
vendor covers the whole pipeline.

**No Admin, Compliance, Models or Usage/Cost APIs.** Governance and cost telemetry must come
from Azure - Cost Management, Monitor, Log Analytics - not Anthropic's first-party surfaces.
This materially shapes an observability design.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**14 tracked capabilities in this area.**

On Hosted on Azure: 5 native, 3 partial, 1 preview, 5 missing.

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `admin-compliance-models-apis` | Missing | Missing | demo<br>(shown, not run by learners) | Admin API, Compliance API and Models API all unsupported |
| `claude-embeddings` | Missing | Missing | core<br>(taught in the main path) | Anthropic ships no embeddings model |
| `fallback-credit` | Preview | Preview | extension<br>(self-paced extension) | beta header fallback-credit-2026-07-01; IS available on Foundry |
| `message-batches-api` | Missing | Missing | demo<br>(shown, not run by learners) | not supported on Foundry |
| `messages-api` | Native | Native | core<br>(taught in the main path) | POST /anthropic/v1/messages; anthropic-version 2026-10-21 (the anthropic 2.x default) and 2023-06-01 both accepted on Hosted on Azure |
| `messages-history-multiturn` | Native | Native | core<br>(taught in the main path) | stateless multi-turn via prior user and assistant messages |
| `one-million-context` | Partial | Partial | core<br>(taught in the main path) | model-dependent; no beta header; standard pricing |
| `sampling-controls-current-models` | Partial | Partial | core<br>(taught in the main path) | model-dependent; current 4.7+ models reject legacy sampling settings |
| `server-side-fallback` | Missing | Missing | core<br>(taught in the main path) | fallbacks parameter unavailable on Foundry; use client-side fallback |
| `stop-reason-values` | Native | Native | core<br>(taught in the main path) | end_turn, max_tokens, stop_sequence, tool_use, pause_turn, refusal and related values |
| `stop-sequences` | Native | Native | demo<br>(shown, not run by learners) | stop_sequences request parameter; stop_sequence echoed when used |
| `token-counting` | Native | Native | core<br>(taught in the main path) | POST /anthropic/v1/messages/count_tokens; free, separate rate limits |
| `tokenizer-generation` | Partial | Partial | core<br>(taught in the main path) | two tokenizer generations coexist in the Azure-hosted model set |
| `usage-and-cost-admin-api` | Missing | Missing | demo<br>(shown, not run by learners) | not supported on Microsoft Foundry; use Azure billing and monitoring |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

Notebooks 02-05 classify retail-banking complaints. It is a deliberately unglamorous scenario, chosen
because it exposes the parts that matter:

- Complaints arrive as free text and must land in a fixed taxonomy - so `stop_reason` and
  truncation matter immediately.
- Volume is high and margins are thin - so token counting and per-model cost calibration are
  not academic.
- Some complaints will trip safety categories - so the `refusal` branch gets exercised on real
  input rather than as a contrived demo.
- The regulator asks how long conversations are retained - and the answer is "our systems
  decide, because the API is stateless".

The deliverable is your first Entra-authenticated Claude call through Foundry, with a working
error-handling branch for every `stop_reason` value.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Messages API** - 60 min, 4 notebook(s). Example scenario: Customer-service complaint classification.

| Notebook | What it covers |
| --- | --- |
| [`02-first-call.ipynb`](../01-messages-api/02-first-call.ipynb) | Your first Entra-authenticated Claude call on Microsoft Foundry |
| [`03-token-counting.ipynb`](../01-messages-api/03-token-counting.ipynb) | Count tokens before you spend on Microsoft Foundry |
| [`04-failure-modes.ipynb`](../01-messages-api/04-failure-modes.ipynb) | Failure modes that do not look alike |
| [`05-improving-the-prompt.ipynb`](../01-messages-api/05-improving-the-prompt.ipynb) | Improve the complaint triage prompt |

**Total: 4 notebook(s), about 60 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

00-setup and 01 complete.

**Cost ceiling: $0.05 per learner for a full run.** The notebooks enforce this with
`BudgetGuard(max_usd=0.05)` and raise `BudgetExceeded` before the call that
would cross it, rather than after. The notebooks use the `small` role (Haiku 5.5).
Ten complaints at roughly 900 input and 250 output tokens on `claude-haiku-5-5` is
about $0.002 at list price. The ceiling is deliberately loose so that experimenting
does not stop you.

The `count_tokens` calls are not billed as inference.

### Data classification

**Synthetic. Classification: Public.** `data/synthetic/complaints.jsonl` contains
44 generated complaints produced by `src/fsi_workshop/generate_data.py` from a
fixed seed. Names, account references and any card numbers are fabricated; card
numbers are Luhn-valid so that validation logic can be exercised, but they belong
to no issuer. Email domains use `.invalid`, which is reserved by RFC 2606 and can
never resolve.

Do not paste real complaint text into this lab.

### Minimum live path and safe stop point

**Required.** This is the first lab that calls the model.

**Safe stop point:** after Step 3. Steps 4 and 5 are valuable but can be done
self-paced. If the room is hitting 429s, cut the batch cell down to three
complaints and move on - the lesson is in the response shape, not the volume.

### Knowledge check

1. `usage.input_tokens` is 940 but your user message counted 610. Where did the
   other 330 come from, and which of them can you cache?
2. A response has `stop_reason: "max_tokens"`. Is the JSON in it safe to parse?
   What should the code do?
3. Why is putting the triage instructions in the `system` parameter better than
   putting them in the first `user` message - give a security reason and a cost
   reason.
4. You get a 401 on the tenth call of a batch after nine successes. Name the two
   most likely causes and how you would tell them apart.
5. Your batch job needs 500 complaints triaged nightly. At the 40 requests per minute default
   how long does that take, and what would you change?

### Stretch challenge

The current script makes one call per complaint. Batch several complaints into a
single call and compare: total tokens, total cost, wall-clock time, and
classification quality. Then decide which you would ship and write down why.

Note that the Message Batches API is **not available** on Foundry, so
"batching" here means putting multiple complaints in one prompt, not using
Anthropic's asynchronous batch endpoint. That constraint is in the compatibility
matrix and it changes the answer.

### Accessibility notes

- All output is plain text with word labels (`GUARDRAIL`, `ROUTE (proposed)`).
  No colour carries meaning.
- `--json` writes the same information to a file for screen-reader use.
- The sequence diagram has alt text and a prose equivalent in section 3.
- No step is timed; you can take as long as you need on Step 5.

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with
source URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Next:** [03 - Prompting and context](03-prompting-and-context.md)
