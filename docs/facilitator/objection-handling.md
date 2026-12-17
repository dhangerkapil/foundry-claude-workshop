# Objection handling guide

A table-driven guide for conversations with customer architects and decision-makers. For each objection: the customer's phrasing, the recommended response, the evidence to cite, and what not to say.

The "what NOT to say" column is the point of this document. Its purpose is to prevent people making claims they cannot support.

---

## Objections

### "Why not just use the Claude API directly? It has the same models."

| | |
|-|--|
| **Recommended response** | You can. The direct Claude API at `api.anthropic.com` works and has more features available, including some that are not yet available on Foundry Hosted on Azure (see the capability list in the architecture briefing). The reason to use Foundry instead is enterprise integration: Entra identity, Azure RBAC, Azure networking, single billing, and Azure monitoring. If those do not matter to your organisation, the direct API is a simpler starting point. If they matter, Foundry is the right path even with the reduced API surface. |
| **Evidence** | Compatibility matrix at `docs/compatibility.md`. Architecture briefing at [`docs/facilitator/architecture-briefing.md`](architecture-briefing.md). |
| **What NOT to say** | "Foundry has everything the direct API has." It does not. There is a material missing-capability list. Saying otherwise will be caught when a developer tries to use it. |

---

### "Why not use GPT models on Foundry? They are fully supported."

| | |
|-|--|
| **Recommended response** | GPT models on Foundry are a valid choice and have a more complete Foundry integration today. This workshop is specifically about Claude's capabilities - extended thinking, the citations pattern, Claude-specific tool use behaviour, and the example scenarios written around those. If your organisation's requirements are model-agnostic, you should evaluate both. This workshop does not run that comparison; it teaches one path. |
| **Evidence** | N/A - this is a framing answer, not a technical claim. |
| **What NOT to say** | "Claude is better than GPT for regulated industries." This claim is not supported by evidence in this workshop. Benchmark comparisons depend heavily on the task, the prompt, and the evaluation methodology. Do not make the claim. |

---

### "Our data cannot leave our region."

| | |
|-|--|
| **Recommended response** | The reference environment uses Hosted on Azure, East US 2, where inference runs through an Anthropic-operated service on Azure infrastructure. A complete residency claim also depends on the selected hosting option and current contractual terms. Validate the current Microsoft data processing agreement and Anthropic terms for the specific deployment before presenting a residency position to a compliance team. |
| **Evidence** | `docs/governance/data-handling.md` for the workshop's approach. Microsoft DPA at https://www.microsoft.com/licensing/docs/view/Microsoft-Products-and-Services-Data-Protection-Addendum-DPA for current contractual terms. |
| **What NOT to say** | "Your data stays in East US 2." This may be technically true at the compute layer today, but it is not a complete answer to a data-residency requirement. Do not assert it without having read and understood the current DPA for this specific service. |

---

### "We cannot get RBAC approved in time. Can we use an API key instead?"

| | |
|-|--|
| **Recommended response** | No. The reference Foundry resource has `disableLocalAuth: true`. The platform itself rejects API keys. There is no key to use even if RBAC approval takes time. The options are: wait for RBAC approval, use a different Azure subscription where you have contributor rights and can set up the role yourself, or use the Anthropic direct API (with a key) for the PoC and accept that the Foundry-specific integration patterns will not be exercised. |
| **Evidence** | `.github/SECURITY.md` explains why the no-key design was chosen. `docs/governance/data-handling.md` covers authentication. |
| **What NOT to say** | "We can temporarily disable the local auth restriction." Do not suggest weakening a security control because RBAC approval is slow. Escalate the RBAC approval instead. |

---

### "Prerelease Agent Framework is not acceptable to our security team."

| | |
|-|--|
| **Recommended response** | That position costs you nothing here. **No notebook in this workshop uses the Microsoft Agent Framework.** The two Agent Framework modules (catalog modules 09 and 10) are `designed`, not built, precisely because the Claude provider for it is prerelease-only - that is written up in [`docs/11-agent-framework.md`](../11-agent-framework.md). All 36 shipped notebooks run without it. The Claude Agent SDK used in notebooks 30-33 is a separate, generally available Anthropic package and is not the Agent Framework. |
| **Evidence** | `config/lab-catalog.yaml` records modules 09 and 10 as `state: designed`. `docs/11-agent-framework.md` explains the prerelease provider. The compatibility matrix notes preview status. |
| **What NOT to say** | "The preview is stable enough for production use." It is not production-supported. Do not say this. |

---

### "The model refuses `temperature`. Is it broken?"

| | |
|-|--|
| **Recommended response** | No, it is working correctly. On the Claude 5 generation models, sampling parameters have been removed. In `anthropic` 2.x, `messages.create()` no longer has `temperature`, `top_p` or `top_k`: passing one raises `TypeError` before any request is sent. A raw HTTPS call still gets HTTP 400 from the platform under both `anthropic-version` values, with different messages: "deprecated for this model" under `2023-06-01`, a schema error ("Extra inputs are not permitted") under `2026-10-21`. The replacement is `output_config.effort`. The same applies to `top_p` and `top_k`. Any existing code using these parameters must be updated. This is a breaking change for code written against earlier Claude versions or against the direct API documentation that still lists `temperature`. |
| **Evidence** | Notebook 04 demonstrates both layers deliberately (the client-side `TypeError` and the raw HTTPS 400 under both API versions). Reviewers [accepted the Haiku and Opus 5.5 run](../../WORKSHOP-VALIDATION-REPORT.md#results-by-notebook) on 16 December 2026. First observed 2026-08-30 (HTTP 400, `` `temperature` is deprecated for this model. ``). |
| **What NOT to say** | "That is a Foundry bug that will be fixed." It is not a bug. It is a design change in the model generation. Do not imply it will be reverted. |

---

### "We need content filtering for a regulated workload."

| | |
|-|--|
| **Recommended response** | Microsoft documents that Foundry does not provide built-in content filtering for Claude models at deployment time. Direct Messages API calls therefore need application-layer input and output controls. Foundry separately supports preview guardrails for hosted agents; an RAI policy attached to the hosted agent screens its input and output. For a regulated workload, select the applicable path, configure the controls, and acceptance-test them against the compliance requirements. |
| **Evidence** | `docs/governance/responsible-ai.md`; Microsoft Learn pages for Claude deployment and [hosted-agent guardrails](https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails). |
| **What NOT to say** | "The default deployment policy provides a content filter for direct Claude calls," or "Foundry has no guardrail option for Claude-based hosted agents." Both statements conflate separate control surfaces. |

---

### "We need batch processing for our nightly job."

| | |
|-|--|
| **Recommended response** | The Anthropic Message Batches API is not available on Hosted on Azure in the reference environment. For a nightly batch job, the alternatives are: sequential calls with a client-side rate limiter and retry logic, Azure Durable Functions for parallel fan-out within the RPM, ITPM, and OTPM limits, or a request to Microsoft for higher quota to support a higher-throughput sequential workload. The Batches API would be preferable for cost reasons (it typically runs at half price asynchronously) but it is not an option here today. |
| **Evidence** | Compatibility matrix: Message Batches API - not available on Hosted on Azure. |
| **What NOT to say** | "Batch processing is coming soon to Foundry." No published Microsoft roadmap is cited here; do not promise delivery dates. |

---

### "40 requests per minute is unusable for our scale."

| | |
|-|--|
| **Recommended response** | For high-volume workloads, the default 40 RPM / 40,000 ITPM / 8,000 OTPM per 5.x model is a real constraint. For this workshop's large-input request profile, ITPM binds first; small frequent requests can bind on RPM, and long generations can bind on OTPM. The options are: request a quota increase (outcome not guaranteed, lead time varies), spread load across the Haiku, Sonnet and Opus 5.5 deployments (each has its own quota), design the application to work within all three limits with client-side queuing, or evaluate another hosting option or quota-backed subscription. A PoC at 5-10 requests per minute still needs token sizing; request count alone does not prove it fits. Global Standard deployments share a subscription-wide pool across regions, so changing region does not add capacity. |
| **Evidence** | Default pay-as-you-go quota for the 5.x models on Microsoft Learn (checked 2026-12-14): 40 RPM / 40K ITPM / 8K OTPM. Earlier reference deployments (2026-09-03) had Sonnet 5 at 20 RPM / 20,000 ITPM. Microsoft Learn separately publishes RPM, ITPM, and OTPM by subscription tier. |
| **What NOT to say** | "You can just request a quota increase and get whatever you need." Quota increases are not guaranteed. Do not promise an outcome Microsoft must approve. |

---

### "Can Claude read our PDFs and documents?"

| | |
|-|--|
| **Recommended response** | Yes, with one limitation. `document` content blocks work on Hosted on Azure with base64 PDF, URL PDF, inline text and nested content-block sources - notebook 15 measures an accepted PDF call. What is missing is the **Files API**, so you cannot upload a document once and reference it by `file_id`; every request carries the bytes. Images work the same way: base64 or URL, no `file_id`. Practically this means re-sending large documents on every call, so for a long document that you query repeatedly, either extract text client-side (pdfplumber, pypdf) and cache the extracted prefix, or accept the repeated upload cost. |
| **Evidence** | Compatibility matrix: `document-content-blocks` - Partial (no `file_id`); `files-api` - Missing (400 by design); `vision-and-pdf` - Partial (base64 or URL only). Notebook 15 measured an accepted PDF call, 4,187 ms, 2026-08-30. |
| **What NOT to say** | "Claude cannot read PDFs on Foundry." It can - just not by `file_id`. Equally, do not promise the Files API; no published delivery date is cited here. |

---

### "How do we know what the model will cost?"

| | |
|-|--|
| **Recommended response** | Pricing for the reference deployments, from https://platform.claude.com/docs/en/about-claude/pricing as of 2026-12-14: Claude Opus 5.5 is $4 per million input tokens and $20 per million output tokens; Claude Sonnet 5.5 is $2 and $10; Claude Haiku 5.5 is $0.10 and $0.50 up to 100K prompt tokens (higher above that). Microsoft documents that Foundry converts token usage into CCU ($0.01 per CCU, MACC-eligible) using those published per-model rates after contractual discounts. The `POST /v1/messages/count_tokens` endpoint lets you estimate token cost before sending a request. Use the customer's Marketplace terms for discounts, currency and tax. |
| **Evidence** | Live probe: `POST /v1/messages/count_tokens` returns HTTP 200, 2026-08-30. [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing) and [Microsoft Foundry CCU billing](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models-billing). |
| **What NOT to say** | Quote a specific dollar figure as a guarantee. Pricing changes. The per-lab cost ceiling in each lab is a ceiling based on the lab's own token counts, not a contractual price commitment. |
