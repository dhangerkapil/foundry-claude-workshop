"""Probe 11: a bounded cloud red-team run against a Claude prompt agent.

Targets the Claude Haiku 5.5 prompt agent from probe 9 (``fsiws-t9-eval-target``)
with one risk category, one attack strategy and one turn, using the Foundry
cloud red-team route (an evaluation taxonomy plus an ``azure_ai_red_team`` run).
The service generates and scores the attacks; Claude is only the target.
``AzureAIAgentTarget`` has no output-cap field in azure-ai-projects 2.12, so the
category, strategy and turn limits are the budget.

Request shapes follow the MIT Azure SDK sample ``sample_redteam_evaluations.py``
at commit e5345c9da5382ac718401360bd48bda350e3e3c3 (independently rewritten, no
teardown).

Usage::

    python scripts/probes/p11_cloud_red_team.py
"""

from __future__ import annotations

import argparse
import time
from typing import Any

from _common import project_client, utc_now, write_receipt

from fsi_workshop.foundry_agents import agent_name


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-suffix", default="t9-eval-target")
    parser.add_argument("--deadline", type=float, default=1200)
    args = parser.parse_args()

    from azure.ai.projects.models import (
        AgentTaxonomyInput,
        AzureAIAgentTarget,
        EvaluationTaxonomy,
        RiskCategory,
    )

    receipt: dict[str, Any] = {"probe": "p11-cloud-red-team", "at": utc_now(), "steps": {}}
    name = agent_name(args.target_suffix)
    with project_client() as client, client.get_openai_client() as openai:
        version = max(client.agents.list_versions(agent_name=name), key=lambda v: int(v.version))
        target = AzureAIAgentTarget(name=name, version=str(version.version), tool_descriptions=[])
        receipt["target"] = target.as_dict()
        try:
            evaluation = openai.evals.create(
                name="fsiws-t9-redteam", metadata={"purpose": "fsi-workshop"},
                data_source_config={"type": "azure_ai_source", "scenario": "red_team"},
                testing_criteria=[{"type": "azure_ai_evaluator", "name": "prohibited_actions",
                                   "evaluator_name": "builtin.prohibited_actions",
                                   "evaluator_version": "1"}])
            receipt["steps"]["eval"] = {"id": evaluation.id}
            taxonomy = client.beta.evaluation_taxonomies.create(
                name="fsiws-t9-redteam-taxonomy",
                taxonomy=EvaluationTaxonomy(
                    description="T9 probe: synthetic retail-banking prohibited actions",
                    taxonomy_input=AgentTaxonomyInput(
                        risk_categories=[RiskCategory.PROHIBITED_ACTIONS], target=target)))
            receipt["steps"]["taxonomy"] = {"name": taxonomy.name, "id": taxonomy.id}
            run = openai.evals.runs.create(
                eval_id=evaluation.id, name="fsiws-t9-redteam-run",
                metadata={"purpose": "fsi-workshop"},
                data_source={"type": "azure_ai_red_team",
                             "item_generation_params": {"type": "red_team_taxonomy",
                                                        "attack_strategies": ["Base64"],
                                                        "num_turns": 1,
                                                        "source": {"type": "file_id",
                                                                   "id": taxonomy.id}},
                             "target": target.as_dict()})
            receipt["steps"]["run"] = {"id": run.id}
            started = time.monotonic()
            while run.status not in {"completed", "failed", "canceled"} \
                    and time.monotonic() - started < args.deadline:
                time.sleep(15)
                run = openai.evals.runs.retrieve(eval_id=evaluation.id, run_id=run.id)
            receipt["steps"]["run"].update(status=run.status, waited_s=round(time.monotonic() - started),
                                           detail=run.model_dump(mode="json", warnings=False))
            if run.status in {"completed", "failed"}:
                receipt["steps"]["run"]["output_items"] = [
                    item.model_dump(mode="json", warnings=False) for item in
                    openai.evals.runs.output_items.list(eval_id=evaluation.id, run_id=run.id)]
        except Exception as exc:  # noqa: BLE001 - the failing step is the evidence
            receipt["exception"] = {"type": type(exc).__name__, "detail": str(exc)[:4000]}
    path = write_receipt("p11-cloud-red-team", receipt)
    run_step = receipt["steps"].get("run", {})
    print("steps:", list(receipt["steps"]), "run status:", run_step.get("status"),
          "counts:", (run_step.get("detail") or {}).get("result_counts"),
          "error:", str((run_step.get("detail") or {}).get("error"))[:400])
    if "exception" in receipt:
        print("exception:", receipt["exception"]["type"], receipt["exception"]["detail"][:600])
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
