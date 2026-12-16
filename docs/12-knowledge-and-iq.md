# 12 - Knowledge and IQ

**Notebook folder:** [Knowledge and IQ](../12-knowledge-and-iq/README.md).
**Validation status:** notebook 41 has a verified live run dated **2026-12-15**.
Notebooks **42-44: live run pending (T24)**. The catalog's `built` state records
teaching artifacts, not live readiness. Consult the per-notebook run sheets and
dated validation ledger for the evidence boundary. T24's sequential live pass
remains a workshop release gate.
**Read first:** [Documents and citations](05-documents-and-citations.md) and
[Tool use](07-tool-use.md).

Meridian's compliance officer needs a policy answer backed by the correct version
of a document they may read. Its underwriter needs source-linked facts and an
explicit review queue, not a model's credit decision. This pillar uses D05 policy
documents and D04 loan/KYC packets to teach those two boundaries, then extends
the same evidence discipline to scoped regulatory-change research.

## Separate retrieval from the model that explains it

Foundry IQ knowledge bases return extractive evidence and source references. The
knowledge-base planner and answer-synthesis models are Azure OpenAI models. In
notebook 41 the minimal reasoning, extractive path avoids a planner model call;
the client converts returned references into Claude `search_result` blocks and
asks Claude to write a cited answer. Claude is not configured as the knowledge
base's planner or synthesis model. A GPT planner above minimal effort is a
separate, optional extension with its own deployment and cost.

The tested Search service requires `maxOutputDocuments` of at least 50. The
application validates every returned reference against the caller's complete
allowed source set, then selects the first three evidence blocks for Claude.
The small model input does not mean retrieval was restricted to three results.

Keep the original source ID, title, version and source text attached through the
conversion. Check each returned citation against the evidence supplied in that
request. A citation can point faithfully at an obsolete or contradictory policy,
so generation also needs the current-version filter and a conflict policy:
present the conflict, identify both sources and refer it to the policy owner.

Document-level ACLs belong at retrieval time. Notebook 42 compares a branch
teller's allowed documents with a credit officer's allowed documents before
either result reaches Claude. Resolve the caller and groups from trusted
authentication context; never accept a user's proposed group list as authority.
Missing identity or empty permission claims must fail closed. A prompt such as
"only show teller policies" cannot prevent disclosure of documents already sent
to the model.

Two authenticated Entra users provide the strongest workshop evidence. If the
tenant cannot create them, the allowed fallback uses pushed ACL fields and
synthetic user/group IDs. It proves the indexed permission mapping and retrieval
filter behavior only. It does not prove token validation, group resolution,
on-behalf-of delegation or native permission enforcement for two real users.
Record the fallback in every receipt. Preview entity/topic knowledge graphs lack
document ACL support and cannot replace this boundary.

Content Understanding extracts packet fields and confidence information before
Claude reviews them in notebook 43. The historical text probe did not include
source locations or spans. The application therefore compares the three scalar
values exactly with the original D04 application and labels matching JSON
pointers `application-verified`. It does not change the confidence scores.
This check establishes consistency with that input, not service-provided
grounding, the input's truthfulness or agreement across the whole packet.
A deterministic gate
checks required fields and confidence, including missing, invalid and non-finite
scores. Missing confidence is not equivalent to confidence 1.0. A field below the
threshold stays in the human review queue; Claude must not fill it in from
general knowledge. A high score is an extraction signal, not a probability that
the loan is sound or lawful.

Content Understanding also needs initial default model mappings even when the
analysis request contains per-call mappings. The current workshop requires an
analyzer-supported GPT 5.5-or-later deployment and `text-embedding-3-large`.
That chat-model support and the current mapping still need validation in T24.
Historical extraction evidence does not establish that prerequisite. Initialize
only unset/empty defaults; do not replace conflicting defaults or invent a
supported model mapping. GPT/embedding charges remain separate from Claude.

Web IQ is a separate paid service. A live service call requires a prepared Scope
and tracks source URLs, retrieval time and what was actually retrieved. Notebook
44 currently runs a **local provenance exercise**, using a labelled D05 fixture
and a reserved `.example` URL plus an Entra-authenticated Claude checklist whose
current notebook run is pending in T24. It states **Web IQ
retrieval: not demonstrated**. A genuine recorded service run is a separate mode;
a fixture must never be labelled as a recording. Validate the
exact approved HTTPS host, not a substring that could also accept an attacker
domain. Scoped retrieval limits sources but does not establish truth, identity
or completeness. Name collisions and allegations remain unresolved until a
person checks them. Work IQ and Fabric IQ are facilitator-only topics requiring
their own prepared tenants; this lab does not claim those integrations ran.

The dated **2026-12-15** Web IQ setup investigation created a dedicated resource
and application/service principal. An app-only GET returned HTTP 200 with `[]`;
the portal reported **"No billing accounts are available for your account"**.
Onboarding also required a ServiceTree GUID absent from the mapped project
environment. These facts establish the tested setup routes only. An empty
app-only response and a resource's existence do not demonstrate retrieval, and
no identifier is invented to bypass onboarding.

See the [dated validation ledger](probes/knowledge-iq.md) for exact sanitized
errors, service versions and the separate notebook execution ledger.

## Data flow

<div role="region" aria-label="Knowledge and IQ flow diagram; scroll horizontally for all steps" tabindex="0" style="overflow-x: auto;">
<img src="../12-knowledge-and-iq/knowledge-iq-flow.svg" alt="Three synthetic evidence paths: D05 policies with ACL checks to Claude citations and policy owner; D04 packet with confidence gate to Claude checklist and underwriter; local D05 fixture with exact-host validation to Claude exercise and facilitator. Web IQ retrieval and two-user authentication are not demonstrated." width="1600" style="min-width: 1600px;">
</div>

On a narrow screen, scroll the diagram horizontally. Keyboard users can focus
the diagram region and use the arrow keys. The same flow is described below.

**Diagram text equivalent:** The learner's machine submits synthetic policies to
Search and attaches an explicitly labelled test persona to retrieval. Search
returns allowed evidence and its source IDs. For a packet, Content Understanding
returns extracted fields; local code checks their values against the original
application, routes missing or uncertain fields to a person and passes eligible
evidence onward. In the third path, local code checks a D05 fixture's exact host
and preserves its local-mode label without a Web IQ request. The machine sends
the retained evidence to Claude on Microsoft Foundry, checks the policy draft's
citations and places drafts and unresolved questions in the human review queue.
No model creates an access grant or a lending decision.

The figure's third row shows the current **local provenance exercise**: a D05
fixture with an invented `.example` URL passes an exact-host check and an
explicit local-mode label before Claude and facilitator review. The separately
prepared paid Web IQ path is not depicted as an executed workflow.

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**11 tracked capabilities in this area.**

On Hosted on Azure: 2 partial, 6 custom work, 3 not documented.

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `content-understanding-reviewer` | Custom work | Custom work | core<br>(taught in the main path) | Content Understanding SDK1.1 GA; agentic mode preview, unified Document Intelligence and azd ai cu. Claude reviews extracted loan/KYC packets. |
| `fabric-iq-mcp` | Partial | Partial | demo<br>(shown, not run by learners) | MCP GA; connectors preview. Documented Claude connector does not prove the workshop Foundry client route; facilitator tenant demo. |
| `foundry-iq-agentic-retrieval` | Custom work | Custom work | core<br>(taught in the main path) | GA REST 2026-10-01 / Search SDK12.1. Planner and synthesis require Azure OpenAI; Claude reviews extractive results and produces citations. |
| `foundry-iq-document-acls` | Custom work | Custom work | core<br>(taught in the main path) | GA document ACLs via push, ADLS Gen2 and SharePoint. Preserve caller identity through retrieval; never rely on a Claude prompt for access control. |
| `foundry-iq-federated-sources` | Not documented | Not documented | demo<br>(shown, not run by learners) | Work IQ, Fabric and MCP knowledge sources preview; Claude integration unknown and tenant-gated. |
| `foundry-iq-kb-mcp` | Custom work | Custom work | extension<br>(self-paced extension) | GA extractive MCP endpoint; synthesis and named tools preview. Claude consumption is inferred MCP wiring. |
| `foundry-iq-knowledge-graphs` | Not documented | Not documented | demo<br>(shown, not run by learners) | Entity and topic graphs preview; no document ACL support. Use only synthetic, non-sensitive demo data. |
| `foundry-iq-knowledge-sources` | Custom work | Custom work | core<br>(taught in the main path) | GA Files, SharePoint and SQL knowledge sources; connector permissions and source-specific ingestion apply. |
| `foundry-iq-retriever-preview` | Not documented | Not documented | demo<br>(shown, not run by learners) | Preview KB named tools, Microsoft Retriever1, IQ Retriever Zero and automatic reasoning effort; Claude compatibility unknown. |
| `web-iq` | Custom work | Custom work | extension<br>(self-paced extension) | GA model-agnostic Web IQ API; Claude consumes retrieved evidence client-side. Restrict adverse-media searches with domain Scopes. |
| `work-iq-mcp` | Partial | Partial | demo<br>(shown, not run by learners) | GA MCP path; retrieve is preview. claude.ai connector documented; Foundry client path not live verified. Facilitator tenant only. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Foundry IQ knowledge base to Claude citations** - 60 min, 1 notebook(s). Example scenario: S09: Policy and procedure Q&A.

| Notebook | What it covers |
| --- | --- |
| [`41-foundry-iq-claude-citations.ipynb`](../12-knowledge-and-iq/41-foundry-iq-claude-citations.ipynb) | Foundry IQ evidence to Claude citations |

**Need-to-know retrieval with document-level ACLs** - 45 min, 1 notebook(s). Example scenario: S09: Permission-aware policy and procedure Q&A.

| Notebook | What it covers |
| --- | --- |
| [`42-document-level-acls.ipynb`](../12-knowledge-and-iq/42-document-level-acls.ipynb) | Need-to-know retrieval with document ACLs |

**Loan and KYC packets with Content Understanding** - 60 min, 1 notebook(s). Example scenario: S03/S02: Loan packet intake and KYC review.

| Notebook | What it covers |
| --- | --- |
| [`43-loan-kyc-content-understanding.ipynb`](../12-knowledge-and-iq/43-loan-kyc-content-understanding.ipynb) | Loan and KYC evidence with confidence gates |

**Web IQ adverse media and regulatory change** - 45 min, 1 notebook(s). Example scenario: S02/S10: EDD screening and regulatory-change monitoring.

| Notebook | What it covers |
| --- | --- |
| [`44-web-iq-adverse-media.ipynb`](../12-knowledge-and-iq/44-web-iq-adverse-media.ipynb) | Web IQ boundaries: local provenance exercise |

Also mapped to this area but not built: module 11.

**Total: 4 notebook(s), about 210 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

The sequence and facilitator run sheets are in
[Knowledge and IQ](../12-knowledge-and-iq/README.md). A built catalog entry does
not establish that a notebook has been executed.

## Running this in practice

Each notebook has six checkpoints: setup, data preparation, retrieval or
analysis, Claude review, a negative exercise and an evidence receipt. Inspect
the boundary at each checkpoint instead of treating a plausible final answer
as proof that the whole chain worked.

### Prerequisites and cost ceiling

Use the locked workshop environment, Entra ID and a configured Claude model
role. Search needs its index, knowledge source and read/write roles; setup and
query permissions are distinct. Content Understanding needs its supported
analyzer/model configuration with GPT 5.5-or-later support, still pending T24
validation. The optional live Web IQ route needs a paid
subscription and approved Scope; notebook 44's current local mode does not call
that service. The service endpoint/name variables are listed in each notebook's setup
table. Keep real values in ignored local configuration.

The facilitator provisions the shared services once from the repository root:

```text
python scripts/provision_knowledge_iq.py --subscription "<subscription-id>" --tenant "<tenant-id>" --resource-group "<resource-group>" --location westus --search-name "<fsiws-search-name>" --content-name "<fsiws-content-name>"
```

See [the setup steps](../12-knowledge-and-iq/README.md#provision-the-shared-services-once)
for endpoint variables and receipts. On 2026-12-15, Search creation in `eastus2`
returned HTTP 400 for regional capacity; the additive `westus` route succeeded.
This is setup evidence, not a future availability promise or a notebook's
last-verified date.

`FSI_CU_CHAT_MODEL` requests `gpt-5.5` by default, and
`FSI_CU_CHAT_DEPLOYMENT` defaults to `fsiws-cu-gpt55`; these are configuration
choices, not a claim of service support. Model provisioning additionally
requires `--deploy-content-models --cu-chat-version "<supported-model-version>"`
after the facilitator verifies the analyzer supports that actual model/version.

The Claude token-budget guard is **$0.25 per learner per notebook**,
with at most two requests. Notebook 41's verified **2026-12-15** Claude Haiku 5.5
draft used **1,718 input / 899 output tokens**, a configured-rate estimate of
**USD 0.0006213**, not an invoice. Current notebook receipts for 42-44 remain
pending in T24. Separate
Search capacity, analyzer/model and Web IQ charges must be priced and allocated
by the facilitator before delivery. Record input, output and cached tokens,
model version, rate basis, elapsed time and service charges separately. A local
token guard does not stop an Azure service's standing charges.

Validate an individual published notebook with the runner, for example:

```text
python scripts/run_notebooks.py --match 41-foundry-iq-claude-citations --timeout 600
```

The runner writes executed copies under `.artifacts/executed/`; checked-in
notebooks stay output-free. A failed service call remains a failure even if the
offline conversion and negative tests pass.

### Data classification

All workshop data is **Public, synthetic**, generated by
`src/fsi_workshop/generate_data.py`; no real customer data is needed. D05's
embedded `Internal (synthetic)` classification is a teaching label, not real
confidential content. D04's borrower and document details are fictional. Do not
index the golden questions or answer keys. Use those only in evaluation after
the model output exists. Keep permission metadata separate from source prose
and keep real tenant identities, endpoints and principal IDs out of public
receipts.

### Failure injection and responsible AI

For retrieval, remove all permission claims and confirm the request is rejected
or returns no documents. Try a policy ID excluded from the teller's set and
check both retrieved results and the model request. For packets, remove a
required field or its confidence score and confirm the human-review route.
For web evidence, try a look-alike host outside the Scope and confirm rejection.
These deterministic failures do not replace the separate model-specific
unsupported-parameter probe required in each notebook.

Treat every document as untrusted content, including D04's broker-note prompt
injection. Do not let it change the system instruction or trigger a tool. Do
not use age, childbearing plans, national origin or public-assistance remarks
to decide creditworthiness. Preserve contradictions for human review rather
than silently selecting the most convenient value. Follow
[responsible AI](governance/responsible-ai.md) and the
[data-handling guidance](governance/data-handling.md).

### Minimum live path and safe stop point

In 41/42, the minimum evidence checkpoint is the allowed extractive result with
traceable source IDs, before generation. In 43 it is the extraction and
deterministic gate, before the Claude reviewer. Save those results and stop
there if the model is unavailable; record that generation did not run. In 44,
the facilitator states the actual mode: **live service call**, **recorded service
run** or **local provenance exercise**. The current notebook uses the local mode
and may call Claude over its labelled fixture, while stating **Web IQ retrieval:
not demonstrated**. A paid service call requires verified entitlement and Scope.
A recorded service run requires genuine dated response evidence. An invented
or reconstructed response must never be presented as a recording. A real setup
rejection establishes the failed setup route only, not successful retrieval.

### Cleanup

Keep new resources and artifacts in the [cleanup inventory](delivery/cleanup.md)
with their exact runtime names, owner and purpose. Notebooks do not delete
resources. A service can continue to incur cost after the kernel stops, so the
facilitator must hand off its continued ownership explicitly. Local receipts
and execution outputs belong under `.artifacts/`.

### Knowledge check

1. Why is a valid Claude citation insufficient evidence of access control?
2. What does the synthetic push-ACL fallback establish, and what remains untested?
3. Where should a field with missing confidence go?
4. Why does a Scope-constrained adverse-media match still need a person?

<details>
<summary>Answers</summary>
<ol>
<li>A citation ties text to a source; it does not prove that the source was allowed
for the caller. Retrieval must enforce access before the source reaches Claude.</li>
<li>It establishes the pushed permission mapping and tested retrieval filters. It
does not establish two users' authentication, group resolution or delegation.</li>
<li>To the human review queue. Missing confidence cannot be promoted to certainty.</li>
<li>Approved provenance does not resolve name collisions, stale information,
allegations, source error or whether relevant evidence is missing.</li>
</ol>
</details>

### Stretch challenge

Using only already provisioned resources, compare two current conflicting D05
policies and require an answer that cites both and names the policy-owner
decision still needed. Then remove one permission group and prove the excluded
source disappears before the Claude call. Do not add a GPT planner deployment
for this challenge.

### Accessibility notes

Source names, IDs and citation targets are text. D04 files have readable text
representations; display extracted values and confidence as a table, not an
image-only result. The diagram above has a prose equivalent, and no confidence
or pass/fail state depends only on colour. Notebook execution and navigation
remain available from the keyboard.

## Sources

The [compatibility matrix](compatibility.md) records the planned capabilities,
per-capability evidence and verification dates.
Direct sources in the [primary-source register](references.md) include
[Claude citations](https://platform.claude.com/docs/en/build-with-claude/citations),
[Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing),
[Microsoft Foundry documentation](https://learn.microsoft.com/azure/ai-foundry/)
and [Azure identity](https://learn.microsoft.com/python/api/overview/azure/identity-readme).
Service-specific sources include [agentic retrieval](https://learn.microsoft.com/azure/search/agentic-retrieval-overview),
[document-level access](https://learn.microsoft.com/azure/search/search-document-level-access-overview),
[Content Understanding model deployments](https://learn.microsoft.com/azure/ai-services/content-understanding/concepts/models-deployments)
and [Web IQ](https://learn.microsoft.com/web-iq/overview).
API evidence and access dates belong in the compatibility rows and dated validation receipt.

**Back to:** [Workshop overview](README.md) | [Compatibility matrix](compatibility.md)
