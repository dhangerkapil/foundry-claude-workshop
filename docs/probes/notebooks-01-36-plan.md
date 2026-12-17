# Notebooks 01-36 and docs 01-11 refresh plan (AgentBus T11)

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Sources: research §4.1, §4.2, §4.5 (row-by-row edits) and the probe evidence in
this folder. Specs are edited in `notebooks_src/01-*` to `09-*` only and rebuilt
with `scripts/build_notebooks.py`; every notebook is then run live with
`scripts/run_notebooks.py --match <prefix>` under the `validation-slot` lease,
on Haiku 5.5 (role `small`) unless a lab needs another role.

## Slices and status

| Slice | Notebooks | Content (research §4.5) | Spec | Live run |
|---|---|---|---|---|
| A | 01-05 | 5.5 line-up, Fable/Mythos gate, quota 40/40K/8K, CCU, Data Zone (01); sampling removed and 400 under both `anthropic-version` values (02, 04) | edited (01, 02, 04) | pending (T24) |
| B | 06-09 | minimum cacheable 512 tokens on 5.5, 1 h TTL, no cache diagnostics (07) | edited (07); 06, 08, 09 to review | pending (T24) |
| C | 10-13 | keep `output_config.format`; Batch API unavailable on Foundry (13) | edited (13); 10-12 to review | pending (T24) |
| D | 14-17 | base64 or URL only, native `search_result`, citations-on-user-text 400 | edited (14, 17); 15, 16 to review | pending (T24) |
| E | 18-21 | per-model thinking matrix (probe 3), per-message effort, `task_budget` (18); 5 min stream idle timeout (19); 512 tokens (20); OTPM (21) | edited (18-21) | pending (T24) |
| F | 22-25 | tool search, async tools, memory tool, `web_search_20250305` | edited (22 live tool-search cell; 23-25 prose) | pending (T24) |
| G | 26-29 | refusal `stop_reason`; Guardrails don't cover Claude deployments | edited (prose) | pending (T24) |
| H | 30-33 | native Foundry env for the Agent SDK, auth precedence | edited (30 env cell rewritten for native mode; 33 prose) | pending (T24) |
| I | 34-36 | model router and BYO gateway (34); toolbox promotion, GA skills (35); agentserver 2.4, `azd`, `rai_config` (36) | edited (prose, Dec probe evidence) | pending (T24) |
| Docs | docs/01-11, architecture, cost model, governance, take-home, facilitator, USE-CASES, NOTICE | prose per task brief | edited (01-11, architecture, cost model, governance, take-home, facilitator, NOTICE); USE-CASES checked, no 5.5-specific content to change | n/a |

## Live-run evidence table (filled per run)

Lead decision, 2026-12-15 16:53 UTC: live notebook runs move out of the lab tasks into AgentBus
task T24 (plan todo p8-live-validation), which runs every notebook in sequence when the host is
quiet. v0.2.0 does not ship without it. T11 attempts on 2026-12-15 (J394, J398, J411) produced
no valid result: on the overloaded host, kernel start-up exceeded 120 s and Azure CLI token
calls exceeded the 300 s cell timeout (nb01, nb02, nb03). None of these attempts reached the model.

| Notebook | Date (UTC) | Model | Result | Notes |
|---|---|---|---|---|
| 01-36 | - | - | live run pending (T24) | offline: build `--check` and `--lint` pass for all specs |

## Rules

- No environment identifiers in committed files (see the team rules in the plan).
- Pathspec commits only; gates from the plan's team rules before each commit.
- Catalog durations for modules 00-24 change only if a lab's real duration changes.

## Open checks for the live run (hand-off to T24)

- nb22 tool-search cell: one live call with `tool_search_tool_regex_20251119` and `defer_loading`; the request shape follows Anthropic's documentation and was not probed before. A 400 prints `FAIL:` and must be recorded here, not hidden.
- nb30: `agent_sdk_env()` now returns the native Foundry block; the old cell read `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` and `ANTHROPIC_SMALL_FAST_MODEL` and would have raised `KeyError`.

- nb17 negative cell: the `search_result_location` citation shape on user text is built from the API reference, not yet probed. The live run must show that the 400 names the citations rule and is not a schema error about the shape.
- nb18: two new 16-token "off" calls on the small role, outside the budget guard, like the legacy `enabled` cell.
- nb04: four raw HTTPS calls (two parameters times two API versions), each expected to return 400.
