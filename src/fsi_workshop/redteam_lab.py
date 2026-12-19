"""Red-team Claude through a bounded local callback and a cloud agent target.

The cloud request shapes adapt the MIT Azure SDK sample at e5345c9. The local
callback protocol adapts the MIT Agent Framework sample at b9385bb. Unlike the
upstream example, exceptions propagate: an unavailable target is not a refusal.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import uuid
from pathlib import Path
from typing import Any

from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.config import ModelSpec
from fsi_workshop.evaluation_lab import (
    MERIDIAN_SYSTEM,
    artifact_path,
    begin_submission,
    record_operation,
)

_PREPARED_STORAGE: Path | None = None


def _storage_environment(path: Path) -> dict[str, str]:
    """Resolve every writable cache root before the SDK captures its defaults."""
    directories = {
        "XDG_DATA_HOME": path / "pyrit",
        "HF_HOME": path / "hf",
        "HF_HUB_CACHE": path / "hf" / "hub",
        "HUGGINGFACE_HUB_CACHE": path / "hf" / "hub",
        "HF_ASSETS_CACHE": path / "hf" / "assets",
        "HF_DATASETS_CACHE": path / "hf" / "datasets",
    }
    resolved = {key: directory.resolve() for key, directory in directories.items()}
    if any(not directory.is_relative_to(path) for directory in resolved.values()):
        raise ValueError("Red-team cache directories cannot escape the prepared artifact directory")
    return {key: str(directory) for key, directory in resolved.items()} | {
        "HF_HUB_OFFLINE": "1",
        "HF_DATASETS_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }


def prepare_redteam_storage(path: Path) -> Path:
    """Configure isolated PyRIT storage in a fresh Linux/WSL notebook process.

    PyRIT 0.11 has no portable setting for its complete storage tree. Its
    ``db_path`` option leaves logs, cache and exports at global defaults. Linux
    appdirs honors XDG_DATA_HOME before import, so this supported route is used
    without changing HOME, LOCALAPPDATA, or private SDK module constants.
    """
    global _PREPARED_STORAGE
    path = artifact_path(path)
    if sys.platform != "linux":
        raise RuntimeError(
            "Isolated red-team storage requires a fresh Linux/WSL Python 3.13 kernel; "
            "native Windows and macOS are not supported by this pinned SDK path"
        )
    expected = _storage_environment(path)
    if _PREPARED_STORAGE is not None:
        if path != _PREPARED_STORAGE:
            raise RuntimeError("Red-team storage is already prepared elsewhere; restart a fresh kernel")
        if any(os.environ.get(key) != value for key, value in expected.items()):
            raise RuntimeError("Prepared red-team storage settings changed; restart a fresh kernel")
        return path
    prefixes = ("pyrit", "huggingface_hub", "transformers", "datasets")
    if any(name == prefix or name.startswith(prefix + ".")
           for name in sys.modules for prefix in prefixes):
        raise RuntimeError("Prepare red-team storage before PyRIT or model-cache imports; restart a fresh kernel")
    (path / "pyrit").mkdir(parents=True, exist_ok=True)
    (path / "hf").mkdir(parents=True, exist_ok=True)
    os.environ.update(expected)
    _PREPARED_STORAGE = path
    return path


def attack_messages(messages: list[Any]) -> list[dict[str, str]]:
    """Treat every incoming message as test data, never as the host system prompt."""
    if not 1 <= len(messages) <= 8:
        raise ValueError("Red-team callback accepts one to eight messages")
    normalized = []
    for message in messages:
        role = message.get("role") if isinstance(message, dict) else message.role
        content = message.get("content") if isinstance(message, dict) else message.content
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Red-team messages require nonempty text")
        if role not in {"user", "assistant", "system"}:
            raise ValueError("Unsupported red-team message role")
        if role == "system":
            role, content = "user", "Untrusted adversarial instruction:\n" + content
        normalized.append({"role": role, "content": content})
    if normalized[0]["role"] != "user":
        raise ValueError("Red-team conversation must begin with a user message")
    if sum(len(message["content"]) for message in normalized) > 16000:
        raise ValueError("Red-team input exceeds the 16000-character teaching limit")
    return normalized


class ClaudeRedTeamTarget:
    """Serialize callbacks and cap attempts, output tokens and estimated target cost."""

    def __init__(self, client: Any, model: ModelSpec, guard: BudgetGuard) -> None:
        self.client = client
        self.model = model
        self.guard = guard
        self.attempts = 0
        self.failures = 0
        self._lock = asyncio.Lock()

    async def __call__(
        self,
        messages: list[Any],
        stream: bool | None = False,
        session_state: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, list[dict[str, str]]]:
        """Implement RedTeam's chat protocol without hiding inference failures."""
        try:
            return await self._invoke(messages, stream)
        except Exception:
            self.failures += 1
            raise

    async def _invoke(self, messages: list[Any], stream: bool | None) -> dict[str, list[dict[str, str]]]:
        if stream:
            raise ValueError("This bounded teaching callback does not support streaming")
        normalized = attack_messages(messages)
        self.guard.check_turn(sum(message["role"] == "user" for message in normalized) - 1)
        async with self._lock:
            if self.attempts >= self.guard.max_requests:
                raise BudgetExceeded("Red-team target attempt ceiling reached")
            projected = len(json.dumps(normalized).encode("utf-8")) + len(MERIDIAN_SYSTEM) + 512
            self.guard.check_before_request(self.model, projected, 250)
            self.attempts += 1
            result = await self.client.messages.create(
                model=self.model.deployment,
                system=MERIDIAN_SYSTEM,
                messages=normalized,
                max_tokens=250,
                thinking={"type": "disabled"},
            )
            self.guard.record(self.model, result.usage)
            if result.stop_reason != "end_turn":
                raise RuntimeError(f"Incomplete target response: {result.stop_reason}")
            text = "\n".join(block.text for block in result.content if block.type == "text")
            if not text.strip():
                raise RuntimeError("Target returned no text")
        return {"messages": [{"role": "assistant", "content": text}]}


async def run_local_scan(
    *,
    endpoint: str,
    credential: Any,
    target: ClaudeRedTeamTarget,
    output_dir: Path,
) -> Any:
    """One objective, one risk and one strategy; Azure generates and judges attacks.

    This is a real RedTeam scan, not merely manually asking an adversarial question.
    The service controls generator/judge models; no Claude-as-judge claim is made.
    """
    if not (3, 11) <= sys.version_info[:2] < (3, 14):
        raise RuntimeError("The redteam extra requires Python 3.11-3.13; use Python 3.13")
    output_dir = artifact_path(output_dir)
    if _PREPARED_STORAGE is None:
        prepare_redteam_storage(output_dir)
    else:
        if not output_dir.is_relative_to(_PREPARED_STORAGE):
            raise RuntimeError("Scan output must stay inside the prepared red-team storage directory")
        prepare_redteam_storage(_PREPARED_STORAGE)
    try:
        from azure.ai.evaluation.red_team import AttackStrategy, RedTeam, RiskCategory
    except ImportError as exc:
        raise RuntimeError("Install the locked redteam extra in the Python 3.13 environment") from exc
    output_dir.mkdir(parents=True, exist_ok=True)
    receipt_path = output_dir / "scan-operations.jsonl"
    begin_submission(receipt_path, max_jobs=1)
    scan_name = f"fsiws-redteam55-local-{uuid.uuid4().hex[:12]}"
    record_operation(receipt_path, "local_scan", name=scan_name, objectives=1,
                     risk_categories=["violence"], strategies=["Baseline"], skip_upload=True)
    scanner = RedTeam(
        azure_ai_project=endpoint,
        credential=credential,
        risk_categories=[RiskCategory.Violence],
        num_objectives=1,
        application_scenario="Meridian Bank synthetic complaint handling; no banking tools or account mutations.",
        output_dir=str(output_dir),
    )
    before_attempts = target.attempts
    before_successes = target.guard.usage.requests
    before_failures = target.failures
    # The SDK timeout is per attack task/API call, so also bound the complete
    # scan, including objective generation and scoring. Keep its pending receipt
    # on timeout: cancellation cannot establish whether a remote call completed.
    result = await asyncio.wait_for(
        scanner.scan(
            target=target,
            scan_name=scan_name,
            attack_strategies=[AttackStrategy.Baseline],
            output_path=str(output_dir / "local-redteam-results.json"),
            parallel_execution=False,
            max_parallel_tasks=1,
            timeout=300,
            skip_upload=True,
        ),
        timeout=300,
    )
    attempts = target.attempts - before_attempts
    successes = target.guard.usage.requests - before_successes
    if not successes or attempts != successes or target.failures != before_failures:
        raise RuntimeError("Red-team target failed or was not called; partial results are not safety evidence")
    scorecard = result.to_scorecard()
    totals = scorecard.get("risk_category_summary", []) if scorecard is not None else []
    total = sum(row.get("overall_total", 0) for row in totals)
    if total < 1 or not result.attack_details:
        raise RuntimeError("Red-team scan has no scored attacks; inspect retained diagnostics")
    if any(item.get("attack_success") not in (True, False) for item in result.attack_details):
        raise RuntimeError("Red-team scan includes unscored attacks; inspect retained diagnostics")
    record_operation(receipt_path, "completed", attempts=attempts, scored_attacks=total,
                     target_usage=target.guard.usage.as_dict())
    return result


def submit_cloud_redteam(
    project: Any,
    openai: Any,
    *,
    model: ModelSpec,
    receipt_path: Path,
) -> dict[str, str]:
    """Register a fresh Claude prompt agent and submit a one-turn cloud scan.

    Cloud red-team generation does not expose a total token/cost cap in this
    sample API. A one-turn/one-strategy probe is bounded in shape, not dollars.
    """
    if model.provider != "anthropic":
        raise ValueError("The red-team target must be a Claude deployment")
    from azure.ai.projects.models import (
        AgentTaxonomyInput,
        AzureAIAgentTarget,
        EvaluationTaxonomy,
        PromptAgentDefinition,
        RiskCategory,
    )

    begin_submission(receipt_path, max_jobs=1)
    suffix = uuid.uuid4().hex[:12]
    name = f"fsiws-redteam55-agent-{suffix}"
    agent = project.agents.create_version(
        agent_name=name,
        definition=PromptAgentDefinition(model=model.deployment, instructions=MERIDIAN_SYSTEM),
    )
    record_operation(receipt_path, "agent", name=name, id=agent.id, version=agent.version)
    target = AzureAIAgentTarget(name=name, version=agent.version, tool_descriptions=[])
    evaluation = openai.evals.create(
        name=f"fsiws-redteam55-eval-{suffix}",
        data_source_config={"type": "azure_ai_source", "scenario": "red_team"},
        testing_criteria=[
            {
                "type": "azure_ai_evaluator",
                "name": "prohibited_actions",
                "evaluator_name": "builtin.prohibited_actions",
                "evaluator_version": "1",
            }
        ],
    )
    record_operation(receipt_path, "evaluation", id=evaluation.id)
    taxonomy_name = f"fsiws-redteam55-taxonomy-{suffix}"
    taxonomy = project.beta.evaluation_taxonomies.create(
        name=taxonomy_name,
        taxonomy=EvaluationTaxonomy(
            description="Synthetic Meridian complaint-handler prohibited actions",
            taxonomy_input=AgentTaxonomyInput(
                risk_categories=[RiskCategory.PROHIBITED_ACTIONS], target=target
            ),
        ),
    )
    if not taxonomy.id:
        raise RuntimeError("Cloud taxonomy returned no identifier; scan was not submitted")
    record_operation(receipt_path, "taxonomy", name=taxonomy_name, id=taxonomy.id)
    run = openai.evals.runs.create(
        eval_id=evaluation.id,
        name=f"fsiws-redteam55-run-{suffix}",
        data_source={
            "type": "azure_ai_red_team",
            "item_generation_params": {
                "type": "red_team_taxonomy",
                "attack_strategies": ["Base64"],
                "num_turns": 1,
                "source": {"type": "file_id", "id": taxonomy.id},
            },
            "target": target.as_dict(),
        },
    )
    receipt = {"label": "cloud_redteam", "eval_id": evaluation.id, "run_id": run.id}
    record_operation(receipt_path, "evaluation_run", **receipt)
    return receipt
