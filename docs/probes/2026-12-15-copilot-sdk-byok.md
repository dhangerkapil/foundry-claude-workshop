# Copilot SDK BYOK against Foundry's /anthropic endpoint (T9 probe 14)

- **Date:** 2026-12-15 (UTC 08:26 and 08:28)
- **Result:** pass with configuration. The Microsoft Copilot SDK's BYOK
  `anthropic` provider reaches Claude on Foundry with an Entra bearer-token
  callback. It works only when the deployment is declared with its canonical
  Claude model id; as a bare pass-through alias the runtime sends `temperature`
  and Claude 5.5 rejects the request.
- **Script:** [`scripts/probes/p14_copilot_sdk_byok.py`](../../scripts/probes/p14_copilot_sdk_byok.py)
- **Packages:** `microsoft-copilot-sdk` 2.0.8 (newest available through the
  corporate package proxy; 2.0.12 exists upstream), Copilot runtime 1.0.121
  (`python -m copilot download-runtime`)
- **Session:** `CopilotClient(mode="empty")` with a spawned stdio runtime and a
  private base directory; `github.capi.enabled: false`; `available_tools: []`; a
  permission handler that rejects every request; provider
  `{"type": "anthropic", "base_url": "https://<your-foundry-resource>.services.ai.azure.com/anthropic", "bearer_token_provider": <Entra token for https://ai.azure.com/.default>}`
- **Raw receipt:** `.artifacts/t9/p14-copilot-sdk-byok/` (gitignored)

| Run | Model selection | Outcome |
| --- | --- | --- |
| 1 | `model="<haiku-deployment>"` (unregistered alias) | token callback called once; one `/v1/messages` call returned 400 `invalid_request_error`: "`temperature` is deprecated for this model."; runtime warned it had no token multiplier for the alias; `session.error`, no reply |
| 2 | `inference.models=[{"id": "<haiku-deployment>", "provider": "foundry", "model_id": "claude-haiku-5-5", "wire_model": "<haiku-deployment>"}]`, `model="foundry/<haiku-deployment>"` | token callback called once; reply **"OK"**; 2,574 input tokens (2,570 written to the prompt cache by the runtime's system prompt) and 4 output tokens |

## What this means

- Entra works: no API key, and the provider callback mints a fresh token when
  the runtime asks for one.
- Declare each Foundry deployment with its canonical `model_id` (and the
  deployment name as `wire_model`). That is what stops the runtime from sending
  sampling parameters that Claude 5.5 rejects.
- The error text in run 1 matches the `2023-06-01` wording recorded on
  2026-12-14, so the runtime probably sends that API version. The probe did not
  capture request headers, so this is inferred.
- Every BYOK session carries the runtime's own system prompt (about 2.5K tokens
  here); budget for it.
