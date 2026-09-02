# Objection handling guide

A table-driven guide for conversations with customer architects and decision-makers. For each objection: the customer's phrasing, the honest answer, the evidence to cite, and what not to say.

The "what NOT to say" column is the point of this document. Its purpose is to prevent people making claims they cannot support.

---

## Objections

### "Why not just use the Claude API directly? It has the same models."

| | |
|-|--|
| **Honest answer** | You can. The direct Claude API at `api.anthropic.com` works and has more features available, including some that are not yet available on Foundry Hosted on Azure (see the capability list in the architecture briefing). The reason to use Foundry instead is enterprise integration: Entra identity, Azure RBAC, Azure networking, single billing, and Azure monitoring. If those do not matter to your organisation, the direct API is a simpler starting point. If they matter, Foundry is the right path even with the reduced API surface. |
| **Evidence** | Compatibility matrix at `docs/compatibility.md`. Architecture briefing at [`docs/facilitator/architecture-briefing.md`](architecture-briefing.md). |
| **What NOT to say** | "Foundry has everything the direct API has." It does not. There is a material missing-capability list. Saying otherwise will be caught when a developer tries to use it. |

---

### "Why not use GPT models on Foundry? They are fully supported."

| | |
|-|--|
| **Honest answer** | GPT models on Foundry are a valid choice and have a more complete Foundry integration today. This workshop is specifically about Claude's capabilities - extended thinking, the citations pattern, Claude-specific tool use behaviour, and the example scenarios written around those. If your organisation's requirements are model-agnostic, you should evaluate both. This workshop does not run that comparison; it teaches one path. |
| **Evidence** | N/A - this is a framing answer, not a technical claim. |
| **What NOT to say** | "Claude is better than GPT for regulated industries." This claim is not supported by evidence in this workshop. Benchmark comparisons depend heavily on the task, the prompt, and the evaluation methodology. Do not make the claim. |

---

### "Our data cannot leave our region."

| | |
|-|--|
| **Honest answer** | The reference environment uses Hosted on Azure, East US 2. Inference runs on Microsoft infrastructure in that region. However, data residency is a legal and contractual question, not a technical one - and the terms governing what Microsoft can do with data sent to a Foundry endpoint, and what Anthropic can see of it for Hosted on Azure vs Hosted on Anthropic, change. This workshop cannot give you a data-residency guarantee. You need to verify the current Microsoft data processing agreement and the current Anthropic terms for your specific deployment type before making a residency claim to your compliance team. |
| **Evidence** | `docs/governance/data-handling.md` for the workshop's approach. Microsoft DPA at https://www.microsoft.com/licensing/docs/view/Microsoft-Products-and-Services-Data-Protection-Addendum-DPA for current contractual terms. |
| **What NOT to say** | "Your data stays in East US 2." This may be technically true at the compute layer today, but it is not a complete answer to a data-residency requirement. Do not assert it without having read and understood the current DPA for this specific service. |

---

### "We cannot get RBAC approved in time. Can we use an API key instead?"

| | |
|-|--|
| **Honest answer** | No. The reference Foundry resource has `disableLocalAuth: true`. The platform itself rejects API keys. There is no key to use even if RBAC approval takes time. The options are: wait for RBAC approval, use a different Azure subscription where you have contributor rights and can set up the role yourself, or use the Anthropic direct API (with a key) for the PoC and accept that the Foundry-specific integration patterns will not be exercised. |
| **Evidence** | `.github/SECURITY.md` explains why the no-key design was chosen. `docs/governance/data-handling.md` covers authentication. |
| **What NOT to say** | "We can temporarily disable the local auth restriction." Do not suggest weakening a security control because RBAC approval is slow. Escalate the RBAC approval instead. |

---

### "Prerelease Agent Framework is not acceptable to our security team."

| | |
|-|--|
| **Honest answer** | That position costs you nothing here. **No notebook in this workshop uses the Microsoft Agent Framework.** The two Agent Framework modules (catalog modules 09 and 10) are `designed`, not built, precisely because the Claude provider for it is prerelease-only - that is written up in [`docs/11-agent-framework.md`](../11-agent-framework.md). All 36 shipped notebooks run without it. The Claude Agent SDK used in notebooks 30-33 is a separate, generally available Anthropic package and is not the Agent Framework. |
| **Evidence** | `config/lab-catalog.yaml` records modules 09 and 10 as `state: designed`. `docs/11-agent-framework.md` explains the prerelease provider. The compatibility matrix notes preview status. |
| **What NOT to say** | "The preview is stable enough for production use." It is not production-supported. Do not say this. |

---

### "The model refuses `temperature`. Is it broken?"

| | |
|-|--|
| **Honest answer** | No, it is working correctly. On the Claude 5 generation models, `temperature` has been deprecated and the platform returns HTTP 400 with the message `` `temperature` is deprecated for this model. `` The replacement is `output_config.effort`. The same applies to `top_k`. Any existing code using these parameters must be updated. This is a breaking change for code written against earlier Claude versions or against the direct API documentation that still lists `temperature`. |
| **Evidence** | Live probe result, 2026-08-30: HTTP 400, message `` `temperature` is deprecated for this model. `` The failure-modes exercise in notebook 04 demonstrates this deliberately. |
| **What NOT to say** | "That is a Foundry bug that will be fixed." It is not a bug. It is a design change in the model generation. Do not imply it will be reverted. |

---

### "We need content filtering for a regulated workload."

| | |
|-|--|
| **Honest answer** | The reference Foundry deployments have a responsible-AI policy named `Microsoft.DefaultV2` attached. Whether that policy actively filters Claude traffic on this endpoint has not been verified. A live probe of the Responses API returned null content filter and null moderation fields, which is suggestive that filtering may not be active, but this is not conclusive evidence either way. For a regulated workload where content filtering is a compliance requirement, you must verify with Microsoft that filtering is active and test that it behaves as your compliance requirements specify. Do not rely on the workshop's observation. |
| **Evidence** | `docs/governance/responsible-ai.md` states this as unverified. Live probe result: null content filter fields in Responses API response, 2026-08-30. |
| **What NOT to say** | "Content filtering is active on Claude traffic." It may not be. Do not claim it until you have verified it with Microsoft and tested it. Do not say "content filtering is not available" either - the situation is genuinely unverified, not confirmed absent. |

---

### "We need batch processing for our nightly job."

| | |
|-|--|
| **Honest answer** | The Anthropic Message Batches API is not available on Hosted on Azure in the reference environment. For a nightly batch job, the alternatives are: sequential calls with a client-side rate limiter and retry logic, Azure Durable Functions for parallel fan-out within the TPM ceiling, or a request to Microsoft for higher quota to support a higher-throughput sequential workload. The Batches API would be preferable for cost reasons (it typically runs at half price asynchronously) but it is not an option here today. |
| **Evidence** | Compatibility matrix: Message Batches API - not available on Hosted on Azure. |
| **What NOT to say** | "Batch processing is coming soon to Foundry." The workshop does not have information on Microsoft's roadmap. Do not speculate about when capabilities will arrive. |

---

### "20 requests per minute is unusable for our scale."

| | |
|-|--|
| **Honest answer** | For high-volume workloads, 20 RPM on Sonnet (and the token ceiling is more likely to bind than the request ceiling) is a real constraint. The options are: request a quota increase (outcome not guaranteed, lead time varies), use `claude-opus-5` at 40 RPM/40,000 TPM, design the application to work within the limit with client-side queuing, or evaluate whether Hosted on Anthropic or a different Foundry region offers higher limits. A PoC at 5-10 requests per minute is comfortably within the limit. A production-bound workload at hundreds of requests per minute is not. |
| **Evidence** | Reference environment quota: Sonnet at 20 RPM / 20,000 TPM, both fully allocated, 2026-08-30. |
| **What NOT to say** | "You can just request a quota increase and get whatever you need." Quota increases are not guaranteed. Do not promise an outcome Microsoft must approve. |

---

### "Can Claude read our PDFs and documents?"

| | |
|-|--|
| **Honest answer** | Yes, with one limitation. `document` content blocks work on Hosted on Azure with base64 PDF, URL PDF, inline text and nested content-block sources - notebook 15 measures an accepted PDF call. What is missing is the **Files API**, so you cannot upload a document once and reference it by `file_id`; every request carries the bytes. Images work the same way: base64 or URL, no `file_id`. Practically this means re-sending large documents on every call, so for a long document that you query repeatedly, either extract text client-side (pdfplumber, pypdf) and cache the extracted prefix, or accept the repeated upload cost. |
| **Evidence** | Compatibility matrix: `document-content-blocks` - Partial (no `file_id`); `files-api` - Missing (400 by design); `vision-and-pdf` - Partial (base64 or URL only). Notebook 15 measured an accepted PDF call, 4,187 ms, 2026-08-30. |
| **What NOT to say** | "Claude cannot read PDFs on Foundry." It can - just not by `file_id`. Equally, do not say the Files API is coming; the workshop has no roadmap information. |

---

### "How do we know what the model will cost?"

| | |
|-|--|
| **Honest answer** | Pricing for the reference deployments, from https://platform.claude.com/docs/en/about-claude/pricing as of 2026-08-30: Claude Opus 5 is $5 per million input tokens and $25 per million output tokens; Claude Sonnet 5 is $2 per million input tokens and $10 per million output tokens. The `POST /v1/messages/count_tokens` endpoint (verified working on this stack) lets you count tokens before sending a request, so you can estimate cost before incurring it. The budget guard in `src/fsi_workshop/budget.py` demonstrates this pattern. Pricing may change - always verify against the current pricing page before quoting a number to a customer. |
| **Evidence** | Live probe: `POST /v1/messages/count_tokens` returns HTTP 200, 2026-08-30. Pricing: https://platform.claude.com/docs/en/about-claude/pricing. |
| **What NOT to say** | Quote a specific dollar figure as a guarantee. Pricing changes. The per-lab cost ceiling in each lab is a ceiling based on the lab's own token counts, not a contractual price commitment. |
