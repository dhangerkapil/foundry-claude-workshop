# 05 - Documents, vision and citations

**Lab:** [Notebooks 14-17 - Documents, vision and citations](../04-documents-and-citations/README.md)
**Read first:** [04 - Structured outputs](04-structured-outputs.md)

Many consequential business processes run on documents: policy wordings, loan files, KYC packs, claims bundles,
annual reports, scanned correspondence. This area is about getting those into Claude and getting
answers back that point at the page they came from.

It is also the area where the Azure hosting choice costs you the most, so read the constraint
before designing an ingestion pipeline.

---

## The constraint: no Files API on Azure hosting

On **Hosted on Anthropic** you can upload a document once, get a `file_id`, and reference it
across many requests. On **Hosted on Azure** the Files API returns 400 by design, and Learn
states plainly that Azure-hosted deployments accept **base64-encoded or URL-based images only**.

That single gap propagates through three capability rows:

| Capability | Hosted on Azure | Hosted on Anthropic |
| --- | --- | --- |
| `files-api` | Missing (400 by design) | Preview |
| `document-content-blocks` | Partial - inline text, content-block, base64 PDF and URL PDF. No `file_id`. | Native - adds `file_id` |
| `image-input-sources` | Partial - base64 and URL only | Native - adds `file_id` |
| `vision-and-pdf` | Partial - base64 or URL images only | Native |

**What this means in practice.** Every request carries the full document bytes. A 40-page claims
bundle re-sent across ten analyst questions is ten uploads, not one upload and ten references.

**What to do about it.** Two things, and they compose:

1. **Cache the document.** A large stable document is exactly what prompt caching is for - put
   the document in the cached prefix and vary only the question. This recovers most of the cost
   you would have saved with a `file_id`. See [Prompting and context](03-prompting-and-context.md).
2. **Use URL PDF sources where the document already has a durable URL**, which avoids
   base64-inflating it through your own request path.

One security note that applies if you *are* on Anthropic hosting: files are **workspace-scoped,
not user- or session-scoped**. Never accept a `file_id` from untrusted input, or one tenant can
reference another's document.

---

## Document content blocks

The Messages schema has `document` blocks distinct from `image` blocks. Sources include base64
PDF, plain text, a nested content block, URL PDF, and `file_id`. Everything except `file_id`
works on Azure hosting.

The nested content-block form is underused and worth knowing: it lets you supply
already-extracted text with your own structure, which is often better than handing Claude a
scanned PDF and hoping. If you already have a document-processing pipeline - and most regulated
customers do - you do not have to throw it away to use Claude.

---

## Citations

Citations are **GA on both hosting types** and they are the reason this area matters more in
regulated workflows than in many other settings.

With citations enabled, Claude's response interleaves citation blocks with text, each pointing at
a span in the source document. The answer is not just "the deductible is 500 EUR" but "the
deductible is 500 EUR" attached to the sentence in the policy wording that says so.

For a regulated workflow that is the difference between an output a reviewer can accept and one
they cannot. An unverifiable extraction has to be re-checked by hand, which removes most of the
value.

### Two things that will bite you

**Citations and structured outputs are mutually exclusive.** Enabling both returns 400. This is
covered in [Structured outputs](04-structured-outputs.md); the answer is the **two-pass
cite-then-structure** pattern, and notebooks 14-17 build it. It is the central technique of this lab, not
a footnote.

**`search_result` blocks are native now, but do not send citations back.** The earlier
conflict between Anthropic's availability matrix and the search-results page is closed: search
result blocks are available on both hosting types, and they are the natural way to feed
retrieved passages to Claude in a citable form. Notebook 17 uses the shape the endpoint accepts:
a string `source`, a required `title`, and `content` as an array of text blocks.

The trap is the API version. The `anthropic` 2.x SDK sends `anthropic-version: 2026-10-21`, and
under that version the API **rejects a non-empty `citations` array on a user `text` block**,
including inside a `search_result`, with HTTP 400. Code that echoes a previous answer's citations
back into the next user turn worked under `2023-06-01` and now fails. Citations are something
Claude returns, not something you send. Notebook 17 has a negative cell for it; the exact
error text is still to be confirmed in the live run.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**6 tracked capabilities in this area.**

On Hosted on Azure: 2 native, 3 partial, 1 missing.

4 of these behave differently depending on hosting type: `document-content-blocks`, `files-api`, `image-input-sources`, `vision-and-pdf`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `citations` | Native | Native | core<br>(taught in the main path) | GA |
| `document-content-blocks` | Partial | Native | core<br>(taught in the main path) | **Azure:** inline text/content/PDF and URL PDF; file_id remains unavailable without Files API **Anthropic:** inline, URL and Files API file_id sources |
| `files-api` | Missing | Preview | extension<br>(self-paced extension) | Files API is Anthropic-hosted only on Foundry. It is separate from Foundry platform tools and filesystem skills. |
| `image-input-sources` | Partial | Native | core<br>(taught in the main path) | **Azure:** base64 and URL images only **Anthropic:** base64, URL and Files API file_id images |
| `search-result-blocks` | Native | Native | core<br>(taught in the main path) | Native on both hosting versions. API 2026-10-21 rejects non-empty citations arrays on user text, including inside search_result. |
| `vision-and-pdf` | Partial | Native | core<br>(taught in the main path) | **Azure:** base64 or URL images only **Anthropic:** adds Files API file_id references |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

Notebooks 14-17 are framed as an **insurance first notice of loss** review: the claim form, a
policy schedule, and photographs of the damage. No FNOL dataset ships - the image and PDF are
generated locally into `.artifacts/` when you run the notebooks, and the citation exercise uses
`data/synthetic/meridian_10k_risk_factors.md`. The framing is the workflow; the artefacts are
whatever is at hand.

It exercises the whole area in one realistic workflow:

- The policy schedule is a **PDF** - document blocks.
- The damage photographs are **images** - base64 or URL, because `file_id` is unavailable.
- The question "is this covered?" must be answered **with the clause that says so** - citations.
- The claims system needs a **structured decision record** - which collides with citations, so
  two-pass.
- The same policy is queried repeatedly across claims - so caching the policy prefix is the
  obvious optimisation, and the lab measures it.

The deliverable is a **cited extraction using the two-pass cite-then-structure pattern**: JSON
your claims platform can ingest, where every material field carries a pointer back to the clause
or the photograph it came from.

If you take one thing from this lab into customer work, it is that pattern. It is the answer to
"can we use an LLM for this if the regulator asks how it decided", and it is not obvious from the
API documentation, because the documentation describes the two features separately and never
mentions that they cannot be combined.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Documents, vision and citations** - 85 min, 4 notebook(s). Example scenario: Insurance claim documents and bank filing citations.

| Notebook | What it covers |
| --- | --- |
| [`14-vision-and-images.ipynb`](../04-documents-and-citations/14-vision-and-images.ipynb) | Vision input with a base64 image |
| [`15-pdf-documents.ipynb`](../04-documents-and-citations/15-pdf-documents.ipynb) | PDF document blocks on the Foundry endpoint |
| [`16-citations.ipynb`](../04-documents-and-citations/16-citations.ipynb) | Native citations over a filing excerpt |
| [`17-search-result-blocks.ipynb`](../04-documents-and-citations/17-search-result-blocks.ipynb) | Search result blocks, and the citations-on-user-text 400 |

**Total: 4 notebook(s), about 85 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `small` (resolves to `claude-haiku-5-5` in the reference environment) |
| Default quota | 40 RPM, 40,000 ITPM and 8,000 OTPM per model and version (the 5.x pay-as-you-go default); preflight reads your deployment's own values |
| Measured image call (earlier line-up) | 81 input tokens, 183 output tokens, 4,440 ms |
| Measured PDF call (earlier line-up) | accepted, 4,187 ms |
| Measured citations call (earlier line-up) | accepted, `stop_reason=max_tokens`, 7,825 ms |
| Measured search-result call (earlier line-up) | accepted, 3,316 ms |
| Measured total cost | Not printed by these executed notebooks |

The measured rows are from 2026-08-30, when the `small` role resolved to `claude-sonnet-5`. They have not been re-measured on Haiku 5.5; they are re-measured in T24 (earlier line-up; live run pending), tracked in [the notebooks 01-36 plan](probes/notebooks-01-36-plan.md). The notebooks do not use `BudgetGuard` and do not print a total cost. Do not present a dollar total for this lab unless you re-run it with telemetry or a budget wrapper.

Microsoft documents that Foundry converts token usage using Anthropic's published per-model rates before CCU billing (USD 0.01 per CCU, MACC-eligible). Estimates use the list prices in `config/models.example.yaml`, checked 2026-12-14: Haiku 5.5 at $0.10 per million input tokens and $0.50 per million output tokens (up to 100K prompt tokens), Sonnet 5.5 at $2 and $10, and Opus 5.5 at $4 and $20. Private-offer discounts, currency conversion and tax are customer-specific.

### Data classification

Synthetic throughout. The image and PDF are generated locally under `.artifacts/`. The filing excerpt is `data/synthetic/meridian_10k_risk_factors.md`, which is fictional. The search-result block is a synthetic snippet with a synthetic source name.

Do not paste real loan files, claims packages, KYC evidence, bank statements, identity documents or material non-public filings into a shared workshop resource.

### Minimum live path and safe stop point

If time is short, run notebooks 15 and 16. They prove the two most useful document behaviours: PDF blocks are accepted and native citations return structured source locations.

Safe stop point is after notebook 16. Notebook 17 is useful for RAG design decisions, but it can be demonstrated by the facilitator if quota is tight.

### Knowledge check

1. What did the image notebook prove, and what did it not prove?
2. Which measured notebook confirmed that PDF document blocks are accepted on this path?
3. Why did the citation notebook's `stop_reason=max_tokens` matter?
4. What fields were required in the accepted search-result block shape?
5. Why are native citation objects preferable to manual citation strings when available?

Answer to 1: it proved the endpoint accepted a base64 image block and returned a cautious description. It did not prove OCR or chart-understanding quality for real documents.

### Stretch challenge

Build a two-pass credit-file pattern. First, ask for a cited answer over the document. Second, pass only the cited answer and citation metadata into a structured-output call that produces a review table. Then test the failure case: a structured-output-with-citations single pass is not the path this lab relies on.

REJECTED: forcing citations and strict structured output into one call, because the compatibility matrix marks that combination as missing due to format conflict.

### Accessibility notes

- The image notebook prints a text description; no learner has to visually inspect the chart to complete the lab.
- Citation counts are printed as numbers per block, so the result is usable without colour.
- When presenting citations, read the cited text and the document title aloud rather than saying "see the highlighted citation".
- The PDF exercise asks for two concrete fields, so screen-reader users can compare the answer without navigating a visual PDF.

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with
source URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Next:** [06 - Model behaviour](06-model-behaviour.md)
