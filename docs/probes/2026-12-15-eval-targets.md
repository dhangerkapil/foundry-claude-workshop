# Claude as a Foundry cloud-evaluation target (T9 probe 9)

- **Date:** 2026-12-15 (UTC 08:14)
- **Result:** not probed: every evaluation run failed at the project's storage
  step before any target was called, for both Claude targets and for a GPT control
  target. Claude-as-target support remains unverified in this environment.
- **Script:** [`scripts/probes/p09_eval_targets.py`](../../scripts/probes/p09_eval_targets.py)
  (request shapes from the MIT Azure SDK samples `sample_agent_evaluation.py` and
  `sample_model_evaluation.py` at `e5345c9da5382ac718401360bd48bda350e3e3c3`)
- **Judge:** `fsiws-gpt-judge`, a new gpt-5.5 (`2026-04-24`) Global Standard deployment
  with capacity 10, created additively for T9 (Claude cannot be the judge)
- **Request budget:** the model targets carry `max_completion_tokens` (128 for
  Claude, 256 for the GPT control). The `azure_ai_agent` target has no
  output-cap field in `azure-ai-projects` 2.12.0 (only `name`, `version`,
  `tool_descriptions` and `tools`), and neither does `PromptAgentDefinition`, so
  the agent run is bounded only by the two-question dataset. No run reached a
  target.
- **Raw receipt:** `.artifacts/t9/p09-eval-targets/` (gitignored)

One evaluation (`builtin.coherence`, judge `fsiws-gpt-judge`, data mapping
`{{item.query}}` and `{{sample.output_text}}`) and three
`azure_ai_target_completions` runs, each with the same two synthetic banking
questions:

| Run | Target | Status | Error |
| --- | --- | --- | --- |
| `claude_agent` | `azure_ai_agent`: `fsiws-t9-eval-target` (Claude Haiku 5.5 prompt agent) | `failed` after about 10 s, 0 items | `ProjectMIUnauthorized`: "The project managed identity could not access the project." Inner: `403 This request is not authorized to perform this operation.`, `ErrorCode: AuthorizationFailure` |
| `claude_model` | `azure_ai_model`: the Claude Haiku 5.5 deployment, `max_completion_tokens` 128 | `failed`, 0 items | same |
| `gpt_model_control` | `azure_ai_model`: `fsiws-gpt-judge` | `failed`, 0 items | same |

The inner response is an Azure Storage firewall rejection (`AuthorizationFailure`
from the storage front end). It is the same prerequisite that blocks Skills
uploads on this project: the linked storage account has public network access
disabled and no private endpoint ([probe 7](2026-12-15-skills-create.md)). The
evaluation and run objects were accepted; only execution failed, and no target
or judge tokens were consumed.

The SDK samples pass the judge as `initialization_parameters={"model": <deployment>}`;
this probe used that key. Because no run reached a judge, it does not confirm or
rule out the alternative `deployment_name` key.

To finish the probe, rerun the script against a project whose storage the
project managed identity can reach. Until then, cloud evaluation of Claude
targets is documentation-only in this matrix.
