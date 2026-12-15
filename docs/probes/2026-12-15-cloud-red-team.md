# Cloud red team against a Claude prompt agent (T9 probe 11)

- **Date:** 2026-12-15 (UTC 08:19)
- **Result:** not probed: the red-team run failed at the project's storage step
  before any attack reached the Claude target.
- **Script:** [`scripts/probes/p11_cloud_red_team.py`](../../scripts/probes/p11_cloud_red_team.py)
  (request shapes from the MIT Azure SDK sample `sample_redteam_evaluations.py` at
  `e5345c9da5382ac718401360bd48bda350e3e3c3`)
- **Target:** `fsiws-t9-eval-target`, a Claude Haiku 5.5 prompt agent
  (`AzureAIAgentTarget`, no tools)
- **Request budget:** `AzureAIAgentTarget` and `PromptAgentDefinition` have no
  output-cap field in `azure-ai-projects` 2.12.0. The run is bounded by one risk
  category, one attack strategy and one turn. No attack reached the target.
- **Raw receipt:** `.artifacts/t9/p11-cloud-red-team/` (gitignored)

| Step | Observed |
| --- | --- |
| `evals.create` (`azure_ai_source`, scenario `red_team`, `builtin.prohibited_actions`) | created (`fsiws-t9-redteam`) |
| `beta.evaluation_taxonomies.create` (`AgentTaxonomyInput`, risk category `prohibited_actions`) | created (`fsiws-t9-redteam-taxonomy`) |
| `evals.runs.create` (`azure_ai_red_team`, strategy `Base64`, one turn) | accepted, then `failed`, 0 items: `ProjectMIUnauthorized`, inner `403 AuthorizationFailure` from storage |

The failure is identical to [probe 9](2026-12-15-eval-targets.md) and has the
same cause: the project's linked storage account rejects the project managed
identity at the network layer. No attack was generated, so this says nothing
about Claude's behavior under attack or about red-team support for Claude
targets.

The service generates and scores the attacks itself; Claude is the target, not
the generator or the judge. To finish the probe, rerun the script against a
project whose storage the project managed identity can reach, and keep the
single-category, single-strategy, one-turn bounds.
