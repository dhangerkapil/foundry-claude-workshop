# 03 - Prompting and context engineering

**Lab:** [Notebooks 06-09 - Prompting and context engineering](../02-prompting-and-context/README.md)
**Read first:** [02 - The Messages API](02-messages-api.md)

Claude's context window is large - up to 1M tokens on current models. The engineering problem
is not fitting content in. It is that **you pay for every token on every turn**, and a
long-running conversation re-sends the same policy document, the same taxonomy and the same
few-shot examples every time.

This area is about making that affordable and stable: caching what does not change, removing
what is no longer needed, and persisting what must outlive the window.

---

## Prompt caching

Mark a stable prefix with a cache breakpoint and subsequent requests that share it read from
cache instead of re-processing. Cache reads are much cheaper than fresh input, and - relevant
to quota planning - **cache reads do not count toward your input TPM limit**.

Two TTLs are available, 5 minutes and 1 hour, with automatic and explicit breakpoints. On
Foundry, caches are **workspace-isolated**.

### Cache-threshold requirement

**The minimum cacheable prompt varies by model, and below it nothing caches and no error is
returned.**

| Model | Minimum cacheable tokens |
| --- | ---: |
| Opus 5.5, Sonnet 5.5, Haiku 5.5 (the workshop roles) | 512 |

### Historical cache thresholds (2026-08-30)

The earlier model documentation used these thresholds. They are preserved for
migration history and do not select the workshop's current roles.

| Earlier model | Minimum cacheable tokens |
| --- | ---: |
| Opus 4.8 | 1,024 |
| Haiku 4.5 | 4,096 |

### Current cache configuration

The workshop records the value per role as `cache_min_tokens` in `config/models.yaml`, and
notebook 07 prints it before relying on caching.

Build a caching demo with a 300-token system prompt and it will work perfectly, cost the same
every time, and report nothing wrong. You will conclude caching does not help. This workshop
sizes the caching lab **above the largest minimum in the deployment set** so the effect is
visible.

A second subtlety: **cache lifetime is measured from the start of the request, not the end of
its response.** A 4-minute streaming response against a 5-minute TTL leaves you one minute, not
five.

---

## Cache invalidation: learn the hierarchy

Caching is only useful if the prefix is stable, and the rules for what breaks it are not
intuitive. The hierarchy is:

```
tools  ->  system  ->  messages
```

A change at one level invalidates that level **and everything below it**.

| Change | Invalidates |
| --- | --- |
| Tool definitions | Everything |
| Web-search toggle, citations toggle, speed | `system` and `messages` |
| `tool_choice`, images | `messages` |
| **`output_config.effort`** | **`messages`, always** |

That last row is a new failure mode and it is absent from any caching material written before
2026. If your application varies effort per request - which is exactly what
[Model behaviour](06-model-behaviour.md) encourages - you are invalidating message-block cache
on every change. Vary effort *between* workloads, not *within* a cached conversation.

**There is an escape hatch.** Instead of editing the top-level `system` field, you can append a
mid-conversation `{"role": "system"}` *message*, and the cached prefix survives. Anthropic lists
it as available on the 5.x models on both hosting types; Microsoft Learn still labels it beta
for Hosted on Azure. The workshop has not probed it on the 5.5 deployments, so confirm it on your
own deployment before you design around it. The dated compatibility evidence
retains the earlier model-specific restrictions; they do not prove current
deployment behavior.

### Foundry API boundary

`cache-diagnostics` (`cache-diagnosis-2026-04-07`) is **Claude API only**. The cache-miss
debugging tool does not exist on Foundry, so diagnosis is from the `usage` fields alone:
`cache_creation_input_tokens` and `cache_read_input_tokens`. Notebooks 06-09 teach reading those
directly, because that is the only instrument you get.

---

## When the conversation outgrows the window

Two beta strategies, and the guidance has changed recently.

**Compaction** (beta header `compact-2026-01-12`) is now the **recommended** long-conversation
strategy, ahead of context editing. Minimum trigger 50,000 tokens, default 150,000.

Two things will catch you:

- **Naming requirement.** The header is `compact-2026-01-12` with hyphens; the edit type is
  `compact_20260112` with underscores. They are not interchangeable and the error message is
  not helpful.
- **Compaction usage is excluded from top-level token counts.** Naive cost tracking silently
  under-reports. If you are showing a customer a cost dashboard, this is how it quietly becomes
  wrong.

**Context editing** (beta header `context-management-2025-06-27`) offers strategies
`clear_tool_uses_20250919` and `clear_thinking_20251015`. If you use both, `clear_thinking`
**must be listed first**.

**Evidence classification:** Foundry support for context editing is attested by the feature
availability matrix, while the context-editing documentation page itself carries no platform
list. Both rows are therefore marked preview and treated as extension material rather than core.

---

## Memory

The memory tool (`memory_20250818`) is **client-side**, and this is the most misunderstood
thing about it. Claude does not gain server state. Claude *requests file operations* under a
`/memories` path, and **your application executes them against storage you control**.

For regulated workloads that is good news: memory contents live in your systems, under your retention policy,
subject to your access controls and your deletion obligations. It is also a warning - you are
implementing a filesystem on behalf of a model, so **path traversal protection is your job**.
The lab keeps it in.

The feature availability matrix lists Memory as available on Microsoft Foundry.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**6 tracked capabilities in this area.**

On Hosted on Azure: 3 native, 2 preview, 1 missing.

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `cache-diagnostics` | Missing | Missing | excluded<br>(deliberately out of scope) | Claude API only |
| `compaction` | Preview | Preview | core<br>(taught in the main path) | Beta on both hosting types; notebook 37 measures it. Sum usage.iterations when measuring total token cost, because top-level usage omits the compaction iteration. |
| `context-editing` | Preview | Preview | core<br>(taught in the main path) | Beta on both hosting types; distinct from server-side compaction. |
| `memory-tool` | Native | Native | extension<br>(self-paced extension) | memory_20250818; client-side persistence under /memories |
| `prompt-cache-invalidation` | Native | Native | core<br>(taught in the main path) | behavioural; teach the invalidation table |
| `prompt-caching` | Native | Native | core<br>(taught in the main path) | Automatic caching, 5-minute and 1-hour TTL; minimum cacheable prompt is 512 tokens on the 5.5 models. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

Notebooks 06-09 analyse **10-K risk-factor sections**. That choice is deliberate:

- A 10-K risk-factor section is genuinely long, genuinely repetitive across companies, and
  genuinely re-analysed many times with different questions. It is the archetypal caching
  workload.
- The stable prefix (the filing) is large enough to clear every model minimum, so caching
  actually engages.
- The varying part (the analyst's question) is small, which is exactly the shape where caching
  pays.
- Comparing risk factors across several filings pushes the conversation long enough that
  compaction becomes a real decision rather than a hypothetical one.

The deliverable is a **cache-stable prompt with regression cases** - tests that fail if someone
later edits the system prompt in a way that silently destroys the cache hit rate. That
regression suite is the part worth taking back to work.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Prompting and context engineering** - 70 min, 4 notebook(s). Example scenario: 10-K risk-factor analysis.

| Notebook | What it covers |
| --- | --- |
| [`06-prompt-contracts.ipynb`](../02-prompting-and-context/06-prompt-contracts.ipynb) | Prompt contracts for grounded risk analysis |
| [`07-cache-ordering.ipynb`](../02-prompting-and-context/07-cache-ordering.ipynb) | Cache ordering: stable text first or no cache hit |
| [`08-long-context.ipynb`](../02-prompting-and-context/08-long-context.ipynb) | Needle-in-context retrieval method |
| [`09-regression-cases.ipynb`](../02-prompting-and-context/09-regression-cases.ipynb) | Regression cases for prompt drift |

**Total: 4 notebook(s), about 70 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `small` (resolves to `claude-haiku-5-5` in the reference environment) |
| Default ceiling | `--max-usd 0.10` |
| Recommended for step 2 | `--max-usd 0.25` |
| Measured cost, all four steps | approximately $0.10 on the earlier Sonnet 5 line-up (2026-08-30); not yet re-measured on Haiku 5.5 |

Measured on 2026-08-30 against the reference Foundry resource, when the `small` role resolved to `claude-sonnet-5`: step 1 $0.036, step 2 $0.017, step 3 $0.013, step 4 $0.031. Haiku 5.5 list prices are a twentieth of Sonnet 5.5's, so expect a much lower figure; they are re-measured in T24 (earlier line-up; live run pending), tracked in [the notebooks 01-36 plan](probes/notebooks-01-36-plan.md).

Steps 1 and 4 are the expensive ones because the structured contract emits six risks with supporting quotes. If you are running a large class, or switch the labs to the `sonnet` or `opus` role, run step 2 as a demonstration rather than having everyone execute it - see the capacity note in the facilitator guide.

### Data classification

Synthetic throughout. `meridian_10k_risk_factors.md` was generated for this workshop. Do not replace it with a real filing containing material non-public information, and do not paste a real customer's document into a shared workshop resource.

### Minimum live path and safe stop point

If time is short, run **step 2 only**. It is the shortest step, the cheapest, and carries the lesson that changes how people build.

Safe stop point is after step 2. Steps 3 and 4 are self-contained and work well as take-home work.

If Haiku 5.5 quota is exhausted, run with `--role sonnet`. Quota is per model and version, so Sonnet 5.5 has its own pool. The cache minimum is 512 tokens on every 5.5 model, so step 2's margin discussion does not change - but the cost does, so raise `--max-usd` to match.

### Knowledge check

1. Why does putting the question before the document destroy caching, even though `cache_control` is on the document?
2. The response arrived with HTTP 200 and unparseable JSON. What is the first field you look at?
3. A citation checker reports that every quote is fabricated. Name two causes other than the model fabricating.
4. Why is `not_stated` more valuable to a credit committee than a longer risk list?
5. Step 3 found the fact at all three positions. What may you conclude about your own 200,000-token corpus?

Answer to 5: nothing. The document is about 1,700 tokens. Step 3 gives you the method; the finding belongs to whatever context length you actually run.

### Stretch challenge

Extend step 4 into a real gate. Add a fourth case asserting that no risk carries `severity: "high"` without a quote containing a number, run the suite against both `claude-haiku-5-5` and `claude-sonnet-5-5`, and record where they differ. Then wire the script's exit code into `.github/workflows/validate.yml` as a manually dispatched job. Document the gate's detection boundaries.

### Accessibility notes

- Every status in the output is a word - `VERBATIM`, `NOT-FOUND`, `PASS`, `FAIL`, `BOTH FACTS`, `INCOMPLETE`. No result depends on colour.
- The step 2 result is four lines of numbers rather than a chart, so it reads correctly in a screen reader and in a terminal without colour support.
- No step is timed. Facilitators must not run step 2 as a race.
- When presenting, read the `cache_write` and `cache_read` figures aloud. Do not say "the highlighted row".

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with
source URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Next:** [04 - Structured outputs](04-structured-outputs.md)
