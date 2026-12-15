# Claude and Foundry probes, 2026-12-15 (AgentBus T9)

This index records the probe list from section 11 of the AgentBus upgrade
research (kept outside the public repository). Each probe has a
sanitized evidence page; raw receipts with real identifiers stay in the
gitignored `.artifacts/t9/` folder. Scripts live in
[`scripts/probes/`](../../scripts/probes/). The account and project appear here
only as `<your-foundry-resource>` and `<project>`.

All calls used Entra ID (no API keys), synthetic prompts and small token
budgets. Claude calls used the Haiku 5.5 and Sonnet 5.5 deployments, Hosted on
Azure; Opus 5.5 received three calls (probe 3: two at 07:47 and one
`between_tools` call at 10:10, added after review).

| # | Probe | Result | Evidence | One-line reason |
| --- | --- | --- | --- | --- |
| 1 | `anthropic-version` 2026-10-21 vs 2023-06-01, direct and through model router | direct: pass; router: fail | [api-versions-router](2026-12-15-api-versions-router.md) | Both versions work direct (T6 receipt); the router returns the same 400 under both because no Anthropic-hosted Claude deployment exists, and an isolated one needs provider attestation and router quota |
| 2 | Token scope accepted by `/anthropic` | pass | [token-scope](2026-12-15-token-scope.md) | `ai.azure.com` and `cognitiveservices.azure.com` audiences both return 200 (T6 receipt; same-day calls corroborate) |
| 3 | Per-model thinking modes on the 5.5 models | pass | [thinking-modes](2026-12-15-thinking-modes.md) | Matches Anthropic's table: `enabled` returns 400 on Haiku and Sonnet (not sent to Opus; documented 400); "off" is `disabled` on Haiku and `between_tools` on Sonnet; on Opus both return 400 (probed) |
| 4 | Web fetch on Azure-hosted Claude | pass (basic version) | [web-fetch](2026-12-15-web-fetch.md) | `web_fetch_20250910` fetches and answers on Haiku and Sonnet 5.5; `web_fetch_20260318` returns 400 |
| 5 | Claude prompt agents with toolbox, A2A, browser and memory-search tools | toolbox: pass; A2A: pass; memory search: fail (Haiku 5.5, Sonnet 5.5); browser: not probed | [prompt-agent-tools](2026-12-15-prompt-agent-tools.md) | Memory search works for a GPT control, but Claude Haiku 5.5 (two runs) and Sonnet 5.5 (one run) never call it; Opus not probed. Browser needs a Playwright workspace whose provider is not registered |
| 6 | Copilot harness with Claude | not probed | [copilot-harness](2026-12-15-copilot-harness.md) | Agent creation with the Microsoft Copilot harness returns 403 "not enabled for this subscription" for Claude and GPT alike |
| 7 | Skills create | fail (environment) | [skills-create](2026-12-15-skills-create.md) | Reused T7/T15 receipts: package-storage 403, then 409 `Creating`; lead disposition Q25 |
| 8 | Toolbox zero-match search | fail | [toolbox-zero-match](2026-12-15-toolbox-zero-match.md) | MCP returns `isError`; the agent runtime ends the run with `tool_user_error` for Claude and GPT |
| 9 | Claude as an evaluation target | not probed | [eval-targets](2026-12-15-eval-targets.md) | All runs, including a GPT control target, fail at project storage (`ProjectMIUnauthorized`, storage 403) before any target call |
| 10 | `rai_config` on a Claude hosted agent, with the fail-open case | guardrail: pass; dangling-policy fail-open: not reproduced; invocations fail-open: not probed | [hosted-rai-config](2026-12-15-hosted-rai-config.md) | DefaultV2 blocks a jailbreak at input stage; a missing policy is now rejected at deploy time; the container has no invocations protocol |
| 11 | Cloud red team against a Claude prompt agent | not probed | [cloud-red-team](2026-12-15-cloud-red-team.md) | Eval and taxonomy are created, the run fails at project storage like probe 9 |
| 12 | APIM `llm-token-limit` and `llm-content-safety` over Claude | not probed | [apim-ai-gateway](2026-12-15-apim-ai-gateway.md) | No APIM v2 or AI Gateway in the validation environment |
| 13 | `AnthropicFoundryClient` emitting `gen_ai.agent.id` | pass (qualified) | [otel-agent-id](2026-12-15-otel-agent-id.md) | Present on the Agent Framework `invoke_agent` span, absent from the client's `chat` span |
| 14 | Copilot SDK BYOK against `/anthropic` | pass (with configuration) | [copilot-sdk-byok](2026-12-15-copilot-sdk-byok.md) | Works with an Entra token callback once the deployment is declared with its canonical model id; a bare alias makes the runtime send `temperature` (400) |

## Resources created by T9

All are new, carry the `fsiws-` prefix and `purpose=fsi-workshop` (tags or
metadata), and are listed in [cleanup.md](../delivery/cleanup.md):

- Model deployment `fsiws-gpt-judge` (gpt-5.5 `2026-04-24`, Global Standard, capacity 10).
- Project connections `fsiws-t9-toolbox-mcp` (`RemoteTool`) and `fsiws-t9-a2a` (`RemoteA2A`), both `UserEntraToken`.
- Prompt agents `fsiws-t9-toolbox-agent`, `fsiws-t9-toolbox-gpt-control`, `fsiws-t9-a2a-target` (incoming A2A enabled), `fsiws-t9-a2a-caller`, `fsiws-t9-memory-agent`, `fsiws-t9-memory-agent-sonnet`, `fsiws-t9-memory-gpt-control`, `fsiws-t9-eval-target`.
- Memory store `fsiws-t9-memory` with two synthetic memory items (from the 08:07 and 10:12 runs, one-hour TTL).
- Evaluations `fsiws-t9-eval-targets` (three failed runs) and `fsiws-t9-redteam` (one failed run), and evaluation taxonomy `fsiws-t9-redteam-taxonomy`.
- Hosted agent `fsiws-t9-rai-default` (version 1, active) and one new Foundry User role assignment for its identity on the Foundry account.
- An isolated AIServices account `<fsiws-router-account>` with no deployments (both deployment attempts were rejected).

Not created: the Copilot harness agents (403) and the `fsiws-t9-rai-dangling`
hosted agent (400).

## Cost

Claude token usage across all probes was roughly 12K input and 1K output tokens
on Haiku 5.5, 2.5K input on Sonnet 5.5 and 22 tokens on Opus 5.5: under USD 0.01
at the configured list prices. The review follow-ups (10:07 to 10:12) added 830
Sonnet 5.5 tokens (memory run, 670 input and 160 output), 71 Haiku 5.5 tokens
(request-cap check, 55 input and 16 output) and one rejected Opus 5.5 call. The
GPT judge (memory extraction 4,727 tokens at 08:07 and 2,796 at 10:12, control
agents about 3K tokens), code-interpreter sessions, the memory store, the
hosted agent's compute session and storage are separate meters that this index
does not total. Rejected requests reported no usage; that is not proof of zero
billing.
