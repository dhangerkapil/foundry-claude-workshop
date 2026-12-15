# 12 - Knowledge and IQ

**Status:** designed. The pillar README and catalog reserve the learning path;
the new notebooks have not been built or live-validated.
**Read first:** [Documents and citations](05-documents-and-citations.md) and
[Tool use](07-tool-use.md).

Meridian's policy assistant retrieves the procedure a colleague is allowed to
read, then asks Claude to explain it with citations. The planned path also turns
synthetic loan and KYC packets into evidence a credit reviewer can check, with an
extension for adverse media and regulatory changes.

## Separate retrieval from the model that explains it

Foundry IQ knowledge bases provide agentic retrieval, citations and knowledge
sources. The planner and answer-synthesis models are Azure OpenAI models; a Claude
application consumes extractive results client-side or through the knowledge-base
MCP endpoint. Claude support on these integration paths is inferred until the
workshop's probes establish the exact request and response shapes.

Document-level ACLs belong at retrieval time. The planned need-to-know exercise
compares the results returned to two test users before either result reaches
Claude. Preview entity and topic knowledge graphs do not support ACLs, so they
cannot replace that boundary in this scenario.

Content Understanding extracts packet fields and confidence information before
Claude reviews them. Low confidence routes to a person. Web IQ is a separate,
paid extension; Work IQ and Fabric IQ demonstrations require a prepared
facilitator tenant. Their availability is not evidence that every learner's
tenant has access.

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

**No notebooks yet.** Modules 11 and 29 and 30 and 31 and 32 cover this area but are still `designed`, not `built` - see [the lab catalog](../config/lab-catalog.yaml). This document is the material that exists today; do not plan a delivery around a notebook that is not here.

<!-- END GENERATED: notebooks -->

The planned sequence is in [Knowledge and IQ](../12-knowledge-and-iq/README.md).
Notebook reservations are scheduling metadata, not runnable lab links.

## Running this in practice

This is preparation guidance for the designed labs. Tested commands, measured
costs and a facilitator run sheet will arrive with each built notebook.

### Prerequisites and cost ceiling

Use Entra ID, a Foundry IQ search service, synthetic policy data and a Claude
deployment. The planner requires an Azure OpenAI deployment above minimal
retrieval effort. The ACL exercise needs two test identities; packet extraction
needs Content Understanding and its supported deployments. Set a per-run token
and resource budget before a live run; no measured ceiling is claimed here.

### Data classification

Use synthetic policies, loan packets and customer identifiers. Record document
permissions separately from retrieved text, and keep real tenant identities and
endpoint names out of committed outputs.

### Minimum live path and safe stop point

No new live path is published yet. The first acceptance checkpoint will be a
permission-filtered extractive result with a traceable source, before synthesis
or any decision about a customer.

### Knowledge check

Which service enforces document access, and which model plans retrieval? Explain
why a well-cited Claude answer does not prove that the caller was allowed to read
the source.

### Stretch challenge

Design a negative ACL case: an excluded policy must remain absent from both the
retrieved evidence and the generated answer.

### Accessibility notes

Keep source names and citation targets readable as text. Provide a tabular
equivalent for packet images and explain confidence values without relying on
colour alone.

## Sources

The [compatibility matrix](compatibility.md) records the planned capabilities,
per-capability evidence and verification dates.
Primary sources include [agentic retrieval](https://learn.microsoft.com/azure/search/agentic-retrieval-overview),
[Content Understanding updates](https://learn.microsoft.com/azure/ai-services/content-understanding/whats-new)
and [Web IQ](https://learn.microsoft.com/web-iq/overview).

**Back to:** [Workshop overview](README.md) | [Compatibility matrix](compatibility.md)
