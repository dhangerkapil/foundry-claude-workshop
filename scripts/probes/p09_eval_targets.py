"""Probe 9: Claude as a Foundry cloud-evaluation target (azure_ai_agent and azure_ai_model).

Creates one bounded evaluation with a GPT judge (Claude cannot be the judge) and
submits ``azure_ai_target_completions`` runs whose targets are a Claude Haiku
5.5 prompt agent and the Claude Haiku 5.5 deployment itself, plus a GPT model
target as a control. Two synthetic questions per run; results are polled to a
terminal state and the output items are kept in ``.artifacts/t9/``.

Budget: the model targets set ``max_completion_tokens``. The ``azure_ai_agent``
target has no output-cap field in azure-ai-projects 2.12 (nor does
``PromptAgentDefinition``), so the agent run is bounded by the two-question
dataset.

Request shapes follow the MIT Azure SDK samples ``sample_agent_evaluation.py``
and ``sample_model_evaluation.py`` at commit
e5345c9da5382ac718401360bd48bda350e3e3c3 (independently rewritten, no teardown).

Usage::

    python scripts/probes/p09_eval_targets.py --judge fsiws-gpt-judge
"""

from __future__ import annotations

import argparse
import time
from typing import Any

from _common import deployment, project_client, utc_now, write_receipt

from fsi_workshop.foundry_agents import agent_name, create_prompt_agent

QUESTIONS = ("In one sentence, what is a card chargeback?",
             "In one sentence, why does a bank run KYC checks?")
TEMPLATE = [{"type": "message", "role": "user",
             "content": {"type": "input_text", "text": "{{item.query}}"}}]


def poll(openai: Any, eval_id: str, run_id: str, deadline_s: float) -> dict[str, Any]:
    started = time.monotonic()
    run = openai.evals.runs.retrieve(eval_id=eval_id, run_id=run_id)
    while run.status not in {"completed", "failed", "canceled"} and time.monotonic() - started < deadline_s:
        time.sleep(10)
        run = openai.evals.runs.retrieve(eval_id=eval_id, run_id=run_id)
    result: dict[str, Any] = {"status": run.status, "waited_s": round(time.monotonic() - started),
                              "run": run.model_dump(mode="json", warnings=False)}
    if run.status in {"completed", "failed"}:
        result["output_items"] = [item.model_dump(mode="json", warnings=False) for item in
                                  openai.evals.runs.output_items.list(eval_id=eval_id, run_id=run_id)]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge", default="fsiws-gpt-judge")
    parser.add_argument("--role", default="small")
    parser.add_argument("--control-model", default="fsiws-gpt-judge")
    parser.add_argument("--deadline", type=float, default=900)
    args = parser.parse_args()

    receipt: dict[str, Any] = {"probe": "p09-eval-targets", "at": utc_now(), "judge": args.judge,
                               "runs": {}}
    claude = deployment(args.role)
    with project_client() as client, client.get_openai_client() as openai:
        version = create_prompt_agent(
            "t9-eval-target", model_role=args.role, client=client,
            instructions="You explain retail-banking terms to a synthetic Meridian Bank customer "
                         "in one plain sentence.",
            description="T9 probe: Claude prompt agent as a cloud-evaluation target.")
        evaluation = openai.evals.create(
            name="fsiws-t9-eval-targets",
            metadata={"purpose": "fsi-workshop"},
            data_source_config={"type": "custom", "include_sample_schema": True,
                                "item_schema": {"type": "object",
                                                "properties": {"query": {"type": "string"}},
                                                "required": ["query"]}},
            testing_criteria=[{
                "type": "azure_ai_evaluator", "name": "coherence",
                "evaluator_name": "builtin.coherence",
                "initialization_parameters": {"model": args.judge},
                "data_mapping": {"query": "{{item.query}}", "response": "{{sample.output_text}}"},
            }],
        )
        receipt["eval_id"] = evaluation.id
        targets = {
            "claude_agent": {"type": "azure_ai_agent", "name": agent_name("t9-eval-target"),
                             "version": str(version.version)},
            "claude_model": {"type": "azure_ai_model", "model": claude,
                             "sampling_params": {"max_completion_tokens": 128}},
        }
        if args.control_model:
            targets["gpt_model_control"] = {"type": "azure_ai_model", "model": args.control_model,
                                            "sampling_params": {"max_completion_tokens": 256}}
        submitted = {}
        for label, target in targets.items():
            data_source = {
                "type": "azure_ai_target_completions",
                "source": {"type": "file_content",
                           "content": [{"item": {"query": q}} for q in QUESTIONS]},
                "input_messages": {"type": "template", "template": TEMPLATE},
                "target": target,
            }
            try:
                run = openai.evals.runs.create(eval_id=evaluation.id, name=f"fsiws-t9-{label}",
                                               metadata={"purpose": "fsi-workshop"},
                                               data_source=data_source)
                submitted[label] = run.id
                receipt["runs"][label] = {"target": target, "run_id": run.id}
            except Exception as exc:  # noqa: BLE001 - a rejected submission is the evidence
                receipt["runs"][label] = {"target": target, "submit_error": {
                    "type": type(exc).__name__, "detail": str(exc)[:3000]}}
        for label, run_id in submitted.items():
            receipt["runs"][label].update(poll(openai, evaluation.id, run_id, args.deadline))
    for label, run in receipt["runs"].items():
        if "submit_error" in run:
            print(f"{label}: submit failed {run['submit_error']}")
            continue
        counts = run.get("run", {}).get("result_counts")
        error = run.get("run", {}).get("error")
        print(f"{label}: {run['status']} counts={counts} error={str(error)[:300]}")
        for item in run.get("output_items", []):
            sample = item.get("sample") or {}
            outputs = [o.get("content") for o in sample.get("output") or []][:1]
            scores = [(r.get("name"), r.get("score"), r.get("passed")) for r in item.get("results") or []]
            print(f"   item {item.get('status')} model={sample.get('model')} "
                  f"error={str(sample.get('error'))[:200]} scores={scores} out={str(outputs)[:160]}")
    path = write_receipt("p09-eval-targets", receipt)
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
