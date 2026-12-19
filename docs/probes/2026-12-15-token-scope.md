# Entra token audience on the /anthropic endpoint (T9 probe 2)

- **Date of evidence:** 2026-12-14 (T6 receipt, reused; not re-probed)
- **Result:** pass. Both audiences are accepted for inference on the
  `/anthropic` endpoint of the reference resource.
- **Evidence:** [`claude-foundry-2026-12-14.md`](claude-foundry-2026-12-14.md), probe 1

| Token scope | Haiku 5.5 (Hosted on Azure) | Sonnet 5.5 (Hosted on Azure) |
| --- | --- | --- |
| `https://ai.azure.com/.default` | 200 under `2023-06-01` and `2026-10-21` | 200 under both |
| `https://cognitiveservices.azure.com/.default` | 200 under both | 200 under both |

Same-day corroboration on 2026-12-15: every T9 direct Messages call (probes 3
and 4) and the Copilot SDK BYOK call (probe 14) used `https://ai.azure.com/.default`
and succeeded. The workshop standardises on that audience and keeps the
Cognitive Services audience as a documented fallback constant.

Two traps from the same T6 receipt still apply:

- The token must be minted in the resource's tenant. A CLI credential that
  defaults to another tenant returns
  `400 Token tenant <other-tenant> does not match resource tenant`; the workshop
  credential passes `AZURE_TENANT_ID`.
- The Claude Code runtime in native Foundry mode requests the Cognitive Services
  audience itself; both audiences being accepted is what makes that work.
