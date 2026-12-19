# Notebook 51 memory source and API audit

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Audited 2026-12-15. **Live run pending (T24)** for notebook 51. This is source/API evidence, not a successful live run.

| Source | Pin and path | What was checked |
| --- | --- | --- |
| Azure SDK for Python (MIT) | `e5345c9da5382ac718401360bd48bda350e3e3c3`, `sdk/ai/azure-ai-projects/samples/memories/sample_memory_basic.py` | Separate chat and embedding deployments; MemoryStoreDefaultDefinition and beta update/search calls. Its deletion operations were not adapted. |
| BethanyJep/Foundry-Agents (MIT) | `bed7bf4caccd89464efe53e3d97358ee4fdd4ccb`, `demo3-run-hosted/src/caldova-ops-runtime/runtime.py` | Durable case IDs, operation IDs and human-review state. The sample distinguishes session files from a hosted state store. This teaching helper demonstrates local persistent disk only. |
| Installed Azure SDK | `azure-ai-projects==2.12.0` | AIProjectClient with allow_preview, beta memory operations, and MemoryStoreDefaultOptions.default_ttl_seconds represented by datetime.timedelta. |

The helper sets a 3,600-second TTL, enables extraction limited to a synthetic
analyst's formatting preference, and disables chat-summary and procedural
memory. AML facts and golden answers do not enter memory. Claude receives the
original case evidence and bounded untrusted recall. Azure OpenAI deployment
families still require a live service check; aliases do not establish support.

The case file persists input digest and intent before a remote effect, then
the returned result and digest. Restart reuses completed stages. Uncertain
stages raise RecoveryRequired instead of automatic replay. This stops at the
remote-effect/receipt crash gap. Hashes detect accidental changes but are not
signatures or approval. Only one writer may use a case directory.

Actual memory and Claude token usage is retained. The shared $0.50 Claude guard
(at most four requests; this exercise sends at most two) does
not cap memory charges; TTL does not cap spend or remove resources. A
successful extraction, recall and draft requires a live notebook receipt.

## Primary sources

- [Pinned memory sample](https://github.com/Azure/azure-sdk-for-python/blob/e5345c9da5382ac718401360bd48bda350e3e3c3/sdk/ai/azure-ai-projects/samples/memories/sample_memory_basic.py)
- [Pinned case pattern](https://github.com/BethanyJep/Foundry-Agents/blob/bed7bf4caccd89464efe53e3d97358ee4fdd4ccb/demo3-run-hosted/src/caldova-ops-runtime/runtime.py)
- [Memory concepts](https://learn.microsoft.com/azure/foundry/agents/concepts/what-is-memory)
