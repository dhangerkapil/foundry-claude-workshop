"""Probe 6: the Microsoft Copilot managed harness with a Claude prompt agent.

SDK 2.12 exposes ``PromptAgentDefinition(harness=MicrosoftCopilotHarness())``
(preview). This probe creates a Claude Haiku 5.5 prompt agent on that harness
with every built-in Copilot tool switched off (no shell, filesystem, web or
sub-agents), and a GPT control agent with the identical definition, then sends
each one tiny prompt.

Usage::

    python scripts/probes/p06_copilot_harness.py
"""

from __future__ import annotations

import argparse
from typing import Any

from _common import PURPOSE, deployment, invoke_agent, project_client, utc_now, write_receipt

from fsi_workshop.foundry_agents import agent_name

PROMPT = "Reply with the single word OK."


def ensure_agent(client: Any, suffix: str, model: str) -> dict[str, Any]:
    from azure.ai.projects.models import (
        MicrosoftCopilotHarness,
        MicrosoftCopilotToolsetDefaultConfig,
        MicrosoftCopilotToolsetPreview,
        PromptAgentDefinition,
    )
    from azure.core.exceptions import ResourceNotFoundError

    name = agent_name(suffix)
    try:
        for version in client.agents.list_versions(agent_name=name):
            if (version.metadata or {}).get("purpose") == "fsi-workshop":
                return {"agent": name, "version": str(version.version), "action": "reused"}
    except ResourceNotFoundError:
        pass
    definition = PromptAgentDefinition(
        model=model, instructions="You are a terse assistant for a bank training lab.",
        harness=MicrosoftCopilotHarness(),
        tools=[MicrosoftCopilotToolsetPreview(
            default_config=MicrosoftCopilotToolsetDefaultConfig(enabled=False))],
    )
    try:
        version = client.agents.create_version(
            agent_name=name, definition=definition, metadata=dict(PURPOSE),
            description="T9 probe: Microsoft Copilot harness, built-in tools disabled.")
    except Exception as exc:  # noqa: BLE001 - a rejected definition is the evidence
        return {"agent": name, "action": "create_failed",
                "error": {"type": type(exc).__name__, "detail": str(exc)[:3000]}}
    return {"agent": name, "version": str(version.version), "action": "created",
            "status": str(getattr(version, "status", ""))}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", default="small")
    parser.add_argument("--control-model", default="fsiws-gpt-judge")
    args = parser.parse_args()

    receipt: dict[str, Any] = {"probe": "p06-copilot-harness", "at": utc_now(), "runs": {}}
    targets = [("claude", "t9-copilot-harness", deployment(args.role))]
    if args.control_model:
        targets.append(("gpt_control", "t9-copilot-harness-gpt", args.control_model))
    with project_client() as client:
        for label, suffix, model in targets:
            created = ensure_agent(client, suffix, model)
            run = invoke_agent(client, created["agent"], PROMPT) if created.get("version") else None
            receipt["runs"][label] = {"model": model, "agent": created, "invoke": run}
            summary = (f"{run['status']} {run.get('http_status') or ''} model={run.get('model')} "
                       f"text={run['output_text']!r:.120} error={str(run.get('error'))[:400]}"
                       if run else created)
            print(f"{label}: {summary}")
    path = write_receipt("p06-copilot-harness", receipt)
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
