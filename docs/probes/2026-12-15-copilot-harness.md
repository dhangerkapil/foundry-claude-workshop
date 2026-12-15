# Microsoft Copilot harness with Claude (T9 probe 6)

- **Date:** 2026-12-15 (UTC 08:12)
- **Result:** not probed: the harness preview is not enabled for the validation
  subscription. Creation was refused with HTTP 403 for a Claude agent and for a
  GPT control alike, so Claude compatibility is still unknown.
- **Script:** [`scripts/probes/p06_copilot_harness.py`](../../scripts/probes/p06_copilot_harness.py)
- **SDK:** `azure-ai-projects` 2.12.0, `PromptAgentDefinition(harness=MicrosoftCopilotHarness())`
  with `MicrosoftCopilotToolsetPreview(default_config=MicrosoftCopilotToolsetDefaultConfig(enabled=False))`,
  so no shell, filesystem, web or sub-agent tool would have been enabled
- **Request budget:** the script invokes a created agent through the shared
  `invoke_agent` helper, which now sends `max_output_tokens` 256 and
  `max_tool_calls` 4 (cap added after the run). Creation failed, so no invocation
  ran in either version.
- **Raw receipt:** `.artifacts/t9/p06-copilot-harness/` (gitignored)

| Agent | Model | Create result |
| --- | --- | --- |
| `fsiws-t9-copilot-harness` | Claude Haiku 5.5 (Hosted on Azure) | 403 `forbidden`: `Agent creation with kind 'prompt' and harness type 'microsoft_copilot_preview' is not enabled for this subscription.` |
| `fsiws-t9-copilot-harness-gpt` | `fsiws-gpt-judge` (gpt-5.5) | same 403 |

No agent version was created, so nothing needs cleanup. The SDK also keeps the
legacy `GitHubCopilotHarness` (`github_copilot_preview`) for compatibility; it was
not tried, because the SDK marks it as replaced by the Microsoft Copilot harness.

This matches decision D8 in the upgrade plan: the Copilot harness is a
tenant-gated, facilitator-tenant demo. To finish the probe, rerun the script in a
subscription enabled for the harness preview.
