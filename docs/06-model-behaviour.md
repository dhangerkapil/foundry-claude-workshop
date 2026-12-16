# 06 - Model behaviour: thinking, effort and streaming

**Lab:** [Notebooks 18-21 - Model behaviour and context efficiency](../05-model-behaviour/README.md)
**Advanced lab:** [Notebook 37 - Long-running Claude](../10-claude-advanced/README.md)
**Read first:** [02 - The Messages API](02-messages-api.md)

Claude can spend more compute before it answers. On a fraud triage queue that is wasted money;
on a credit decision it is the difference between a usable answer and a plausible one. This area
is about the controls for that trade, and it contains **the most disruptive breaking change in
the current Claude API**.

---

## The breaking change: extended thinking is gone on 4.7+ and the 5.5 models

If you have Claude code written before 2026, this is the line that stops working:

```python
thinking={"type": "enabled", "budget_tokens": 10000}   # 400 on Opus, Sonnet and Haiku 5.5 (probed)
```

The error is explicit:

> `"thinking.type.enabled" is not supported for this model. Use "thinking.type.adaptive" and
> "output_config.effort" to control thinking behavior.`

**But the models still disagree, and this is the part that catches people.** Adaptive thinking
works on all three 5.5 models. What differs is how you turn thinking *off*. The workshop probed
it on 2026-12-15 (Hosted on Azure, `anthropic-version: 2026-10-21`;
[evidence](probes/2026-12-15-thinking-modes.md)):

| `thinking` value | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
| --- | --- | --- | --- |
| field omitted or `adaptive` | 200 | 200 | 200 (`adaptive` probed; omitted not sent) |
| `enabled` + `budget_tokens` | **400** | **400** | 400 (documented, not sent) |
| `between_tools` | 400 | 200 (thinking off) | 400 |
| `disabled` | 200 (thinking off) | 400 | 400 |

So there is **no single "off" value** across the 5.5 family: Haiku uses `disabled`, Sonnet needs
`between_tools`, and on Opus 5.5 both returned 400 - the probe found no way to turn its thinking
off, and Anthropic's table lists none. `adaptive` is the portable default.

Older models add more variation: Sonnet 4.6 supports adaptive thinking and deprecates extended
thinking, and **Haiku 4.5** (retiring on Foundry 2027-02-22) rejects adaptive thinking and
requires extended thinking - the exact inverse. Code that applies one fix across a mixed fleet
breaks part of it. Any thinking-aware application must branch on model capability, which is why
this workshop keeps `thinking_modes` per role in central configuration rather than scattering
conditionals.

---

## Effort: the actual dial

`output_config.effort` is the primary cost, latency and quality control on current models.

```python
output_config={"effort": "low"}    # low | medium | high | xhigh | max
```

Three things to internalise:

- **It lives at `output_config.effort`, not inside the `thinking` object.** This is the most
  common placement error.
- **The default is `high`.** Setting `effort: "high"` is identical to omitting it entirely, so
  if you are trying to reduce cost, `high` is not the lever - `medium` or `low` is.
- **Changing the top-level `output_config.effort` invalidates message-block cache.** Vary the
  top-level effort between workloads, not within a cached conversation. To change effort part-way
  through a conversation and keep the cached prefix, use the per-message effort beta instead
  (see [Long-running conversations](#long-running-conversations-compaction-task-budgets-threads-and-per-message-effort)
  below and notebook 37). See [Prompting and context](03-prompting-and-context.md).

No beta header is required.

### `xhigh` versus `max`: equivalent on 5.5, not on older models

On the 5.5 family, `xhigh` is equivalent to `max`, as Microsoft Learn states ("the `xhigh` level
produces the same result as `max`"). That is not true of every model. Anthropic describes them as
**distinct levels with different model support** in earlier model documentation.
Use the current deployment's supported levels.

Historical source note retained 2026-12-16 from the earlier workshop
documentation; original verification date not recorded: Opus 4.6 and Sonnet 4.6
were described as supporting `max` but not `xhigh`. The quoted source called
`xhigh` "a newer level; some models that support `max` don't support `xhigh`".
This is preserved documentation history, not a new live probe.

So do not carry effort settings over from an older model without checking. Notebook 18 sends all
five levels to your deployment and prints which ones it accepts.

This is a good example of why the compatibility matrix exists. A reasonable engineer reading only
one page would write code that is right for one model and wrong for another.

---

## Determinism on current Claude models

Reaching for `temperature=0` to make output deterministic fails on the 5.5 models. `temperature`,
`top_p` and `top_k` are removed from the `anthropic` 2.x SDK (passing one raises `TypeError`
before a request is sent), and a raw request that sends one gets HTTP 400 under both
`anthropic-version` values. See [The Messages API](02-messages-api.md).

The replacement lever is effort. State this explicitly when a customer asks "how do we make it
deterministic": sampling controls cannot guarantee determinism; use effort, a well-specified
schema and evaluation instead.

---

## Interleaved and long-running thinking

**Interleaved thinking** is the exception where `budget_tokens` may exceed `max_tokens`, because
the budget spans all thinking blocks within one assistant turn. It is an extended-thinking
interaction, and the 5.5 models reject extended thinking, so it applies only to older models that
still accept it. It is model-dependent, and marked partial and gated for that reason.

**Long-running thinking** has a practical Foundry consequence. Anthropic advises batch processing
for thinking budgets above 32K to avoid networking issues, system timeouts and open-connection
limits. **Foundry does not support the Batch API.** So the recommended mitigation is unavailable
and the workshop answer is smaller budgets, explicit retries and deliberate timeout handling.

That is worth saying plainly rather than repeating Anthropic's guidance as though it applied
here. It does not.

---

## Long-running conversations: compaction, task budgets, threads and per-message effort

Notebook 37 (folder `10-claude-advanced/`, in progress) teaches four beta controls for a
conversation that runs long, on an S04 credit review over a 60,000-token synthetic case file:

| Control | Beta header | What it changes | What it does not change |
| --- | --- | --- | --- |
| Compaction (`context_management` edit `compact_20260112`) | `compact-2026-01-12` | Above the trigger (minimum 50,000 input tokens) the service summarises earlier history into a `compaction` block that later turns can be answered from | It is not free and not guaranteed to save: every summarising pass is billed, appears only in `usage.iterations`, and can repeat on later turns (the 2026-12-15 probe compacted twice in a row) |
| Task budget (`output_config.task_budget`) | `task-budgets-2026-03-13` | Claude sees a token countdown for the task and paces itself; minimum total 20,000 | It is advisory. `max_tokens` stays the hard cut-off and an Azure budget stays the spend control |
| Per-message effort (empty `role: "system"` message with `output_config.effort`) | `mid-conversation-output-config-2026-07-01` | Effort for later turns, without editing the top-level request, so the cached prefix survives | It does not apply to a `user` turn that holds only tool results |
| Message thread (`thread` field, SDK `client.beta.messages.thread`) | `message-threads-2026-08-12` | The service keeps the conversation for minutes, so requests carry only new messages | Price and rate limits are unchanged. A thread refuses the ordinary compaction edit; it accepts only `compact_20260112` with `pause_after_compaction: true` and no custom `instructions` (or `clear_thinking_20251015` with `keep: all`) |

Mid-conversation `role: "system"` messages (no beta on the Anthropic API) are documented
inconsistently for Foundry, so notebook 37 measures the outcome instead of asserting it.
Probe status and observed results: `docs/probes/2026-12-15-long-running-claude.md`.

---

## Streaming

Server-sent events, GA on all platforms, no caveats. Straightforward - and important for
perceived latency once effort is above `low`, because a `max`-effort response can take a long
time to produce its first token.

The operational relevance is not cosmetic: an analyst watching a blank screen for forty seconds
abandons the tool. Streaming is often the difference between an adopted internal tool and a
shelved one.

One limit to design for: a stream that sends no event for about **5 minutes** (the idle timeout)
is closed, and `anthropic` 2.x raises `APIConnectionError` mid-iteration. Keep `max_tokens`
bounded, catch that error, and treat partial text as incomplete rather than retrying blindly.

---

## Not available: fast mode

`fast-mode`, the request-level switch, is Claude API first-party only. It is explicitly not
available on Claude Platform on AWS or on partner-operated cloud platforms, which includes
Foundry. Customers who have read about it will ask; the answer is no, with a citation.

Do not confuse it with `claude-opus-5-5-fast`, a separate Hosted on Azure deployment that Foundry
retires on 2027-01-15. The workshop does not point any role at it.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**12 tracked capabilities in this area.**

On Hosted on Azure: 4 native, 3 partial, 4 preview, 1 missing.

1 of these behave differently depending on hosting type: `claude-mid-conversation-system`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `adaptive-thinking` | Native | Native | core<br>(taught in the main path) | Adaptive thinking is the default on the 5.5 family. Turning it off is model-specific on Hosted on Azure (probed 2026-12-15) - Haiku 5.5 accepts disabled, Sonnet 5.5 needs between_tools, and Opus 5.5 returned 400 for both (Anthropic's table lists no off value for it). |
| `claude-message-threads` | Preview | Preview | core<br>(taught in the main path) | Beta message threads; planned long-running conversation lab. |
| `claude-mid-conversation-system` | Preview | Native | core<br>(taught in the main path) | role: system within conversation history; accepted live on Hosted on Azure 2026-12-15 (Haiku 5.5); Learn labels it beta and the Anthropic platform table says unavailable, so notebook 37 keeps measuring it. |
| `claude-per-message-effort` | Preview | Preview | core<br>(taught in the main path) | Beta per-message effort; distinct from GA request-level output_config.effort. |
| `claude-task-budgets` | Preview | Preview | core<br>(taught in the main path) | Beta; constrain a long credit-memo run with a task token budget. |
| `effort` | Native | Native | core<br>(taught in the main path) | output_config.effort; low\|medium\|high\|xhigh\|max; default high; no beta header |
| `effort-xhigh-vs-max` | Native | Native | core<br>(taught in the main path) | On the 5.5 family, xhigh is equivalent to max; verify each deployment before reusing older-model effort settings. |
| `extended-thinking-legacy` | Partial | Partial | core<br>(taught in the main path) | rejected with 400 on Haiku 5.5 and Sonnet 5.5 (probed); Opus 5.5 documented but not sent |
| `fast-mode` | Missing | Missing | excluded<br>(deliberately out of scope) | Direct Claude API fast-mode switch: historical pricing evidence says first-party only. Separate Azure-hosted claude-opus-5-5-fast is tracked in its own row; this API-switch evidence was not reverified by T8. |
| `interleaved-thinking` | Partial | Partial | gated<br>(has a prerequisite or caveat) | extended-thinking-only interaction; model-dependent |
| `long-running-thinking-requests` | Partial | Partial | gated<br>(has a prerequisite or caveat) | thinking budgets above 32k can hit networking timeouts; batch guidance unavailable on Foundry |
| `streaming` | Native | Native | core<br>(taught in the main path) | SSE |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

Notebooks 18-21 run two contrasting workloads deliberately:

- **Contact-centre triage** - very high volume, tight latency budget, simple classification.
  The right answer is low effort on a cheap model, and the lab proves it is good enough rather
  than assuming.
- **Credit-risk analysis** - low volume, tolerant of latency, expensive to get wrong. The right
  answer is high effort, and the lab shows what the extra spend actually buys.

Running both through the same harness makes the point that "which model and how much effort" is
a per-workload decision with a measurable answer, not a global default someone picks once.

The deliverable is an **effort sweep with measured cost and latency** - a table of effort level
against tokens, wall-clock time and CCU for your own workload. That table is the artefact to take
to a customer, because it replaces an argument about model choice with a measurement.

At 75 minutes this is the joint-longest block in the workshop, tied with the Claude Agent SDK
notebooks. It is also the one that most often changes what people do at work.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Model behaviour and context efficiency** - 115 min, 4 notebook(s). Example scenario: Fraud operations and credit-risk workloads.

| Notebook | What it covers |
| --- | --- |
| [`18-thinking-and-effort.ipynb`](../05-model-behaviour/18-thinking-and-effort.ipynb) | Adaptive thinking and effort |
| [`19-streaming.ipynb`](../05-model-behaviour/19-streaming.ipynb) | Streaming messages |
| [`20-prompt-caching-measured.ipynb`](../05-model-behaviour/20-prompt-caching-measured.ipynb) | Prompt caching measured on a 10-K excerpt |
| [`21-token-counting-and-limits.ipynb`](../05-model-behaviour/21-token-counting-and-limits.ipynb) | Token counting and shared limits |

**Long-running Claude: compaction, task budgets, threads and effort** - 45 min, 1 notebook(s). Example scenario: S04: Credit memo and covenant monitoring.

| Notebook | What it covers |
| --- | --- |
| [`37-long-running-claude.ipynb`](../10-claude-advanced/37-long-running-claude.ipynb) | Long-running Claude: compaction, task budgets, threads and effort |

**Total: 5 notebook(s), about 160 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `small` (resolves to `claude-haiku-5-5` in the reference environment) |
| Default quota | 40 RPM, 40,000 ITPM and 8,000 OTPM per model and version (the 5.x pay-as-you-go default, subscription-wide); preflight reads your deployment's own values |
| Notebook 18 guard | `BudgetGuard(max_usd=0.08, max_requests=8)` |
| Notebook 18 measured spend (earlier line-up) | approximately $0.0087 over 5 requests |
| Notebook 18 measured tokens (earlier line-up) | 330 input tokens and 800 output tokens |
| Notebook 20 guard | `BudgetGuard(max_usd=0.08, max_requests=5)` |
| Notebook 20 measured spend (earlier line-up) | approximately $0.0133 over 4 requests |
| Notebook 20 measured usage (earlier line-up) | 67 billed input tokens, 410 output tokens, cache write 3,352 tokens, cache read 3,350 tokens |

The measured rows are from 2026-08-30 on the earlier Opus 5 / Sonnet 5 line-up, when the `small` role resolved to `claude-sonnet-5`. They have not been re-measured on Haiku 5.5; they are re-measured in T24 (earlier line-up; live run pending), tracked in [the notebooks 01-36 plan](probes/notebooks-01-36-plan.md). Notebook 19 printed token counts and timings but not cost. Notebook 21 printed token counts, timings and quota arithmetic but not cost.

Microsoft documents that Foundry converts token usage using Anthropic's published per-model rates before CCU billing (USD 0.01 per CCU, MACC-eligible). Estimates use the list prices in `config/models.example.yaml`, checked 2026-12-14: Haiku 5.5 at $0.10 per million input tokens and $0.50 per million output tokens (up to 100K prompt tokens), Sonnet 5.5 at $2 and $10, and Opus 5.5 at $4 and $20. Private-offer discounts, currency conversion and tax are customer-specific.

### Data classification

Synthetic throughout. Fraud prompts are fictional and the filing excerpt is `data/synthetic/meridian_10k_risk_factors.md`. Do not paste real fraud cases, cardholder data, customer notes, Suspicious Activity Report details, KYC documents or non-public filings into the shared workshop endpoint.

### Minimum live path and safe stop point

If time is short, run notebooks 18 and 20. They cover the highest-risk implementation traps: outdated thinking syntax and cache-prefix invalidation.

Safe stop point is after notebook 20. Notebook 21 is strongly recommended for
facilitators before a live class because it compares RPM and ITPM for the
workshop request profile and explains the separate OTPM boundary.

### Knowledge check

1. What exact legacy thinking setting failed?
2. Which adaptive effort values were accepted in the executed run?
3. Why should code not index `content[0]` when adaptive thinking is enabled?
4. What usage fields prove a prompt-cache write and read?
5. Why does the token-counting notebook avoid creating a deliberate 429?

Answer to 4: `cache_creation_input_tokens` proves a write and `cache_read_input_tokens` proves a read. Normal `input_tokens` alone is not enough.

### Stretch challenge

Add a small helper that normalises response content into:

- final text blocks;
- thinking blocks, if present;
- citation blocks, if present;
- final usage;
- stop reason.

Use it in the streaming and adaptive-thinking notebooks. Then run the same prompt twice and record whether the thinking block appears both times. State the result as an observation, not a guarantee.

REJECTED: writing application code that assumes a fixed content block order, because adaptive thinking is non-deterministic.

### Accessibility notes

- Streaming events are printed as text event names. No result depends on animation or colour.
- Cache outcomes are numeric fields, not a chart. Read `cache_write` and `cache_read` aloud when presenting.
- The class-capacity section prints a table-like list with labels for each value.
- Do not present latency as a race. Network and service conditions vary.

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with
source URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Next:** [07 - Tool use](07-tool-use.md)
