# Per-model thinking modes on Claude 5.5, Hosted on Azure (T9 probe 3)

- **Date:** 2026-12-15 (UTC 07:47)
- **Result:** pass. Every observed outcome matches Anthropic's documented per-model table.
- **Script:** [`scripts/probes/p03_thinking_modes.py`](../../scripts/probes/p03_thinking_modes.py)
- **Endpoint:** `https://<your-foundry-resource>.services.ai.azure.com/anthropic/v1/messages`, raw HTTPS, Entra token for `https://ai.azure.com/.default`, `anthropic-version: 2026-10-21`
- **Deployments:** Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5, all `model.version` 2 (Hosted on Azure), Global Standard
- **Prompt:** "Reply with the single word OK.", `max_tokens` 64 (1088 for the `enabled` case, which needs `budget_tokens` 1024)
- **Raw receipt:** `.artifacts/t9/p03-thinking/` (gitignored; holds request IDs)

The Opus 5.5 deployment also serves other work on the reference account, so it
received only two calls: one positive and one documented negative.

## Observed matrix

| `thinking` value | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
| --- | --- | --- | --- |
| field omitted | 200 `end_turn` | 200 `end_turn` | not sent |
| `{"type": "adaptive"}` | 200 `end_turn` | 200 `end_turn` | 200 `end_turn` |
| `adaptive` + `display: "summarized"` + `effort: "low"` | 200 `end_turn` | 200 `end_turn` | not sent |
| `{"type": "enabled", "budget_tokens": 1024}` | 400 | 400 | not sent (documented 400) |
| `{"type": "between_tools"}` | 400 | 200 `end_turn` | not sent (documented 400) |
| `{"type": "disabled"}` | 200 `end_turn` | 400 | 400 |

Exact error texts:

- `enabled` on Haiku and Sonnet: `"thinking.type.enabled" is not supported for this model. Use "thinking.type.adaptive" and "output_config.effort" to control thinking behavior.`
- `between_tools` on Haiku: `"thinking.type.between_tools" is not supported for this model.`
- `disabled` on Sonnet: `To turn thinking off on this model, send "thinking": {"type": "between_tools"} instead of {"type": "disabled"}. The model does not think before responding. The short updates it writes between tool calls come back as thinking blocks.`
- `disabled` on Opus: `"thinking.type.disabled" is not supported for this model. Use "thinking.type.adaptive" and "output_config.effort" to control thinking behavior.`

Every 200 response returned a single `text` block ("OK"), 16 to 18 input and 4
output tokens. On this trivial prompt adaptive thinking produced no `thinking`
block, so the probe says nothing about how often each model thinks on real work.

## What this means for the labs

1. **No single "thinking off" value works across the 5.5 family.** Haiku turns
   thinking off with `disabled`; Sonnet needs `between_tools`; Opus cannot turn it
   off at all. Code that sends one value to every role fails on at least one model.
2. **`enabled` with `budget_tokens` is rejected on every 5.5 model.** Use
   `adaptive` plus `output_config.effort`.
3. **`adaptive`, or omitting `thinking`, works on all three** and is the portable
   default.

Source for the documented table:
[Anthropic thinking documentation](https://platform.claude.com/docs/en/build-with-claude/thinking),
"Supported models" table, fetched 2026-12-15. These results confirm it for the
Hosted on Azure deployments only; Hosted on Anthropic deployments were not probed.
