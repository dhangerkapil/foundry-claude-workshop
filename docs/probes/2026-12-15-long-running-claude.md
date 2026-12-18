# Long-running Claude features on Hosted on Azure (notebook 37)

Status: **all 11 rows observed live** (rows 1 to 10 in J432, row 11 in J446 at 15:25 UTC, about USD 0.025 more).
Probe job J432 ran on 2026-12-15 between 15:00 and 15:03 UTC against the workshop's
Claude Haiku 5.5 `small` deployment (Hosted on Azure), `anthropic` 2.18.0, default
`anthropic-version: 2026-10-21`, Entra ID authentication. Six billed requests used
29,682 input and 960 output tokens, about USD 0.0034 at the configured prices; the
refused requests were rejected before inference. Request IDs are omitted.

Script: `.artifacts/t12/probe_nb37.py` (gitignored; raw output in
`.artifacts/t12/probe_nb37.json`). Environment identifiers are not recorded here.

| # | Request | Documented expectation (source) | Observed |
| --- | --- | --- | --- |
| 1 | `role: "system"` message after the user turn, `client.messages.create`, no beta | Anthropic: GA on Claude 5.5, no beta. Anthropic platform table: not available on Foundry. Learn: beta. Repository row: `conflict` | 200 `max_tokens`: accepted. With `max_tokens` 200 the whole budget went to thinking (200 thinking tokens), so allow more output when you use it |
| 2 | Empty `role: "system"` message with `output_config.effort`, beta `mid-conversation-output-config-2026-07-01` | Beta, Foundry listed for Claude Haiku 5.5 with thinking on | 200 `end_turn`, 0 thinking tokens at `low`: accepted |
| 3 | Same as 2 without the beta header | 400 `messages.N.output_config: Extra inputs are not permitted` | 400 `messages.0.output_config: Extra inputs are not permitted` |
| 4 | `output_config.task_budget` total 20,000, beta `task-budgets-2026-03-13`, streamed | Beta on Foundry; minimum total 20,000 | 200 `end_turn`; `usage.iterations` present with one `message` iteration |
| 5 | Task budget total 5,000 | 400 (below minimum) | 400 `` `task_budget.total` must be at least 20,000 tokens for this model. `` |
| 6 | Task budget without the beta header | 400 | 400 `output_config.task_budget: Extra inputs are not permitted` |
| 7 | Two turns through `client.beta.messages.thread(...)`, beta `message-threads-2026-08-12` | Beta on Foundry; same price, smaller requests | 200 on both turns; turn 2 sent one new message and was billed 292 input tokens, history included |
| 8 | `thread` field without the beta header | 400 | 400 `thread: Extra inputs are not permitted` |
| 9 | Thread plus `compact_20260112` in one request | Refused: threads cannot be combined with compaction | 400 `thread_unsupported_request`: a thread accepts only `clear_thinking_20251015` with `keep: all`, or `compact_20260112` with `pause_after_compaction: true` and no `instructions` |
| 10 | Compaction trigger 10,000 input tokens | 400: minimum trigger is 50,000 | 400 `context_management.edits.0.compact_20260112: trigger.value must be at least 50000` |
| 11 | Compaction, trigger 50,000, on the S04 case file (73,572 counted tokens) | Beta on Foundry; response carries a `compaction` block and `usage.iterations` | 200 `end_turn`, content `compaction`, `thinking`, `text`. `usage.iterations`: compaction 73,712 in / 2,000 out, then message 73,668 in / 1,256 out; top-level usage shows only the message iteration. Follow-up turn with the reply appended: compaction again (74,993 in / 1,500 out), then message 189 in / 490 out, and the answer said the summary no longer held the packet figures. `context_management.applied_edits` was empty on both. (The earlier J432 attempt at 29,028 tokens stayed below the trigger.) |

## What changed in the workshop because of this probe

- Row 1 contradicts the Anthropic platform-availability table, which lists mid-conversation system messages as unavailable on Foundry. The observed result is acceptance on this deployment and date; Learn's beta label stands as the maturity statement.
- Row 9 is more specific than the documentation summary "threads cannot be combined with compaction": the `pause_after_compaction` form is accepted. Notebook 37 teaches the refused form and names the accepted one.
- Row 11: top-level `usage` under-reports a compacted turn by more than half here, so notebook 37 records `BudgetGuard` usage from the summed iterations. The second compaction on the follow-up turn and the lost figures are recorded as observed; the reason for the repeated compaction was not established in this probe.
- Row 11 also led to a correction: the S04 case file must exclude `loan_packets/answer_key.json` (grading material), and it was too short to reach the trigger without it. Notebook 37 now adds the credit policies and a bounded D02 account extract, and checks the 50,000 to 100,000-token window with `count_tokens` before sending.

## Sources

- Anthropic: Compaction, Task budgets, Message threads, Effort, Claude in Microsoft Foundry documentation (platform availability table as bundled with the Claude API reference used on 2026-12-15).
- Microsoft Learn: Claude models in Microsoft Foundry.
- Ignite 2026 upgrade research, section 4.2 (unpublished maintainer notes).
