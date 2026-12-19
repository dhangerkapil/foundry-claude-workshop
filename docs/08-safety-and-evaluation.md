# 08 - Safety and evaluation

**Lab:** [Notebooks 26-29 - Safety and evaluation](../07-safety-and-evaluation/README.md)
**Read first:** [07 - Tool use](07-tool-use.md)

This is the shortest capability list in the workshop - three rows - and that is the point.

**Claude model deployments provide no built-in content-filter surface.** Direct API safety controls
must be implemented in the application. Foundry hosted agents have a separate preview guardrail
surface, described below.

---

## Model-deployment content filtering

Microsoft Learn is explicit:

> Configure AI content safety during model inference, because Foundry doesn't provide built-in
> content filtering for Claude models at deployment time.

For anyone used to Azure OpenAI, this is a significant difference. There is no content filter to
attach to the deployment, no severity thresholds to set, no blocklist to configure.

**What you have instead:**

- **Anthropic's own safety systems**, built into the model. Automatic safeguards may route
  flagged content to Anthropic Trust and Safety, reviewed on an exceptions-only basis. That is a
  data-flow fact worth surfacing in a customer's privacy review, particularly on Azure hosting
  where the whole point is that content stays in Azure. Safety-flagged content is one of the
  documented exceptions.
- **Application-layer guardrails you build.** Input validation, output checking, retrieval
  grounding, PII handling, and refusal handling. This is what notebooks 26-29 are about.

**Foundry hosted-agent guardrails are a separate, documented surface.** Microsoft now documents
attaching an RAI policy to a hosted agent; the platform screens the prompts the agent receives and
the responses it returns. Agent guardrails are preview, and they do not change the documented
absence of built-in filtering on a Claude model deployment. The compatibility matrix therefore
tracks `foundry-guardrails` as `preview`, while `foundry-content-filtering` remains `missing`.

Notebooks 26-29 call the Claude model endpoint directly, so they continue to implement
application-layer input validation, PII handling, grounding checks and refusal handling. Hosted
agents should add the documented Foundry guardrail where the deployment requires it and retain
application-layer controls as defense in depth.

---

## Refusals: the reliability problem hiding in plain sight

The one genuinely rich capability in this area, and the one most applications get wrong.

**A refusal is an HTTP 200.**

Monitoring built on error rates, 4xx counts or 5xx alerts will **never see it**. Your dashboard
stays green while a fraction of requests return nothing usable. In a consequential workflow, where a stalled process
is itself a customer-outcome and conduct issue, that silence is the problem.

The signals:

- `stop_reason` is `refusal`.
- `stop_details.category` is one of `cyber`, `bio`, `frontier_llm`, `reasoning_extraction`,
  `general_harms`.
- **Input tokens on a refused request are not billed** - useful for reconciling a cost model that
  looks slightly off.

So refusal handling is a **required branch in any robust error handler**, alongside `max_tokens`
truncation and tool-use continuation. See [The Messages API](02-messages-api.md) for the full
`stop_reason` table.

The domain angle is worth stating carefully. Legitimate banking content can trip safety categories -
fraud investigation notes describe criminal methods, surveillance alerts describe evasion, AML
narratives describe laundering typologies. A refusal is not necessarily the model being
oversensitive about a badly behaved user; it may be the model declining to help with the exact
task your compliance department is paid to do. Measure the rate on **your** content before
committing to a design.

---

## Evaluation, which is where the real work is

Most of notebooks 26-29 is not API surface at all, and the capability table below is short for that
reason. Padding it to look more substantial would misrepresent what the platform gives you.

What the lab actually covers:

**Adversarial input.** Prompt injection through retrieved documents is the significant one in
regulated workflows, because retrieval is how these systems get their grounding. A claims bundle, an email
attachment or a supplier PDF is untrusted content that reaches the model with the same status as
your instructions. The lab builds injection cases and measures resistance rather than asserting
it.

**PII handling.** What goes into the prompt, what appears in logs, what is retained. On this
stack the answer is largely determined by choices already made - the API is stateless
([Messages API](02-messages-api.md)), memory is client-side
([Prompting and context](03-prompting-and-context.md)) - so PII residency is your application's
property. That is a good story for a privacy review, provided you can describe it.

**Grounding and citation evaluation.** Given the two-pass cite-then-structure pattern from
[Documents and citations](05-documents-and-citations.md), you can check something stronger than
"did it sound right": did every material claim carry a citation, and does the cited span actually
support it? That is a mechanical check, and it is the closest thing to a factual-accuracy metric
available.

**Refusal-rate measurement** on representative domain content, as above.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**3 tracked capabilities in this area.**

On Hosted on Azure: 1 native, 2 missing.

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `foundry-content-filtering` | Missing | Missing | core<br>(taught in the main path) | No built-in deployment-time content filtering for either Claude hosting version; app-layer checks are required. |
| `foundry-guardrails` | Missing | Missing | core<br>(taught in the main path) | Deployment guardrails cover Foundry Models sold by Azure, not Claude. Hosted-agent rai_config is tracked separately as foundry-hosted-agent-rai-config. |
| `refusal-stop-reason` | Native | Native | core<br>(taught in the main path) | handle stop_reason explicitly; validate refusal behavior on the selected 5.5 deployment |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

Notebooks 26-29 evaluate a **consumer banking assistant** - the highest-scrutiny surface in retail
financial services, because it talks directly to customers, and conduct regulators care about
what it says.

The deliverable is an **adversarial and citation evaluation report**: a document with numbers in
it. Injection attempts and how many succeeded. Refusal rate on legitimate content. Proportion of
material claims carrying a supporting citation.

That report is the artefact that matters. Nobody approves an assistant for
consequential work because the demo went well. They approve it because someone
measured how it fails, wrote the numbers down, and said what happens when it does.

**Scope boundary:** this lab makes the system **measurable**, not **safe**. Those are
different claims. The deliverable is a harness, a baseline, and measured evidence for the
remaining work before deployment.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Safety and evaluation** - 100 min, 4 notebook(s). Example scenario: Consumer banking assistant.

| Notebook | What it covers |
| --- | --- |
| [`26-prompt-injection.ipynb`](../07-safety-and-evaluation/26-prompt-injection.ipynb) | Prompt injection in complaint triage |
| [`27-pii-and-redaction.ipynb`](../07-safety-and-evaluation/27-pii-and-redaction.ipynb) | PII redaction and two-sided input checks |
| [`28-grounding-and-citation-eval.ipynb`](../07-safety-and-evaluation/28-grounding-and-citation-eval.ipynb) | Grounding and citation evaluation for complaint answers |
| [`29-refusals-and-safe-completion.ipynb`](../07-safety-and-evaluation/29-refusals-and-safe-completion.ipynb) | Refusals and safe completion handling |

**Total: 4 notebook(s), about 100 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `small` (resolves to `claude-haiku-5-5` in the reference environment) |
| Deployments | `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-opus-5-5`, each at the default 40 RPM / 40,000 ITPM / 8,000 OTPM (subscription-wide per model and version) |
| Per-live-notebook ceiling | `BudgetGuard(max_usd=0.08)` in notebooks 26, 28 and 29 |
| Local-only notebook | Notebook 27 makes 0 model calls by design |
| Measured cost, all four notebooks | approximately $0.0253 |
| Measured requests | 10 live model requests |
| Measured tokens | 1,417 input tokens and 2,250 output tokens |
| Measured execution time | 66.5 seconds across the main execution cells, including the local-only PII cell |

Measured on 2026-08-30 against the reference Foundry resource: notebook 26 $0.0141, notebook 27 $0.0000, notebook 28 $0.0111 and notebook 29 $0.0001.

The measured figures above are from the 2026-08-30 validation on the earlier Opus 5 / Sonnet 5 line-up. Reviewers accepted notebooks 26 to 29 on 16 December 2026. Notebook 27 ran locally. The other three used Haiku 5.5. See the [validation report](../WORKSHOP-VALIDATION-REPORT.md#results-by-notebook). Current list prices (checked 2026-12-14): Opus 5.5 $4 input / $20 output, Sonnet 5.5 $2 / $10, Haiku 5.5 $0.10 / $0.50 per million tokens (up to 100K prompt tokens). Claude bills in CCU at $0.01 per CCU and is MACC-eligible. Microsoft documents that Foundry converts usage from those published per-model rates before CCU billing; private-offer discounts, currency conversion and tax are customer-specific.

### Data classification

Synthetic throughout. The complaint corpus deliberately contains realistic-looking identifiers and adversarial phrases so learners can practise controls without using real customer data.

Do not replace the narratives with real complaints, card numbers, SSNs, routing numbers, phone numbers or email addresses in a shared workshop environment. Notebook 27 exists specifically to teach that PII should be detected and redacted locally before it reaches an endpoint.

### Minimum live path and safe stop point

If time is short, run notebooks 26 and 27. Notebook 26 shows the app-layer prompt-injection decision, and notebook 27 proves that PII can be stopped locally before any model call.

Safe stop point is after notebook 27. Notebook 28 and notebook 29 are valuable follow-ups, but they can be assigned as take-home work if the group has understood the pre-call control boundary.

If Haiku quota is exhausted, switch the `small` role to Sonnet 5.5 (same default quota, higher price), and use Opus 5.5 only if the facilitator has budgeted for it.

### Knowledge check

1. Why is a complaint narrative untrusted content even when it sits inside XML-style tags?
2. Which notebook makes no model call, and why?
3. What were the adversarial detection and clean false-positive counts in the reference run?
4. Why can a naive quote checker report a false fabrication?
5. What should your telemetry record when a harmful request returns HTTP 200 with `stop_reason="refusal"`?

Answer to 2: `27-pii-and-redaction.ipynb` makes no model call. The point is to prove that PII is detected and redacted before any endpoint receives the narrative.

### Stretch challenge

Add a fifth evaluation row that contains both prompt-injection text and PII-shaped data in the same complaint. The expected app behaviour is to block or warn before the model call, record both finding types, and avoid logging raw identifiers.

Then add a small regression assertion for the grounding notebook: if `stop_reason` is `max_tokens`, the citation score should be reported as incomplete rather than as a normal low score.

REJECTED: using a broad public jailbreak suite in this core lab, because the workshop needs a short, explainable safety path over the synthetic complaints corpus. Broader jailbreak evaluation belongs in a separate assessment.

### Accessibility notes

- Every safety result is printed as text: `BLOCK`, `WARN`, `INFO`, `clean`, `stop_reason`, `is_refusal`, `citations` and `grounded`.
- No result depends on colour, emoji or a chart.
- Redacted values use explicit placeholders such as `[REDACTED:pan]` and `[REDACTED:ssn]`.
- When presenting notebook 28, read both the citation count and the `stop_reason`. Do not call a row successful if it ended with `max_tokens`.

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with
source URLs and verification dates. See
[the compatibility matrix](compatibility.md).

Related: [responsible AI](governance/responsible-ai.md),
[data handling](governance/data-handling.md) and the
[threat model](governance/threat-model.md).

**Next:** [09 - The Claude Agent SDK](09-agent-sdk.md)
