"""Exercise the hosted entry points with synthetic Messages responses only."""

import importlib.util
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from fsi_workshop import config, hosted_lab
from fsi_workshop.foundry_agents import zip_source

ROOT = Path(__file__).resolve().parents[2]
HOSTED = ROOT / "src" / "hosted_agents"
MESSAGES = "fsi-claude-hosted"
HARDENED = "fsi-hardened-agent"
SWEEP = json.dumps({
    "operation": "payment_exception_sweep", "business_date": "2026-12-15",
    "exceptions": [{"synthetic": True, "payment_id": "PAY-2026-000001"}],
})


def test_thinking_helper_ships_in_both_standalone_runtimes(tmp_path, monkeypatch):
    shared = ROOT / "src" / "fsi_workshop"
    helper = (shared / "thinking.py").read_bytes()
    archive = zip_source(HOSTED / MESSAGES)
    assert archive == zip_source(HOSTED / MESSAGES)
    with zipfile.ZipFile(io.BytesIO(archive)) as code:
        assert code.read("fsi_workshop/thinking.py") == helper
        assert "fsi_workshop/__init__.py" in code.namelist()

    package = tmp_path / "src" / "fsi_workshop"
    package.mkdir(parents=True)
    for name in ("__init__.py", "config.py", "thinking.py", "budget.py"):
        shutil.copyfile(shared / name, package / name)
    shutil.copytree(HOSTED / HARDENED, tmp_path / "src" / "hosted_agents" / HARDENED)
    cfg = config.load_models_config(ROOT / "config/models.example.yaml")
    monkeypatch.setattr(config, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(config, "get_config", lambda: (None, cfg))
    monkeypatch.setattr(hosted_lab, "load_hosted_case", lambda: {})
    staged = hosted_lab.stage_runtime()
    assert (staged / "runtime/fsi_workshop/thinking.py").read_bytes() == helper


def runtime(monkeypatch, tmp_path, name, family="sonnet"):
    """Replace the hosted platform, credentials and transport before loading main."""
    model = config.ModelSpec(deployment="alias", model_id=f"claude-{family}-5-5",
                             input_cost_per_mtok=2, output_cost_per_mtok=10)
    for key in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_FOUNDRY_API_KEY",
                "ANTHROPIC_FOUNDRY_AUTH_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("ANTHROPIC_MODEL", model.deployment)
    monkeypatch.setenv("FSI_CLAUDE_MODEL_ID", model.model_id)
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_RESOURCE", "example")
    monkeypatch.setenv("FOUNDRY_PROJECT_ENDPOINT", "https://example.services.ai.azure.com/api/projects/unit")
    host = SimpleNamespace(response_handler=lambda function: function)
    monkeypatch.setitem(sys.modules, "azure.ai.agentserver.responses", SimpleNamespace(
        CreateResponse=object, ResponseContext=object, ResponsesAgentServerHost=lambda: host,
        TextResponse=lambda *args, text: text))
    monkeypatch.setitem(sys.modules, "azure.identity.aio", SimpleNamespace(
        DefaultAzureCredential=MagicMock, get_bearer_token_provider=lambda *_: None))
    monkeypatch.setitem(sys.modules, "hosted_lab", hosted_lab)
    monkeypatch.setitem(sys.modules, "mcp", SimpleNamespace(ClientSession=object))
    monkeypatch.setitem(sys.modules, "mcp.client.streamable_http", SimpleNamespace(
        streamable_http_client=None))
    spec = importlib.util.spec_from_file_location("offline_hosted", HOSTED / name / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = tmp_path
    (tmp_path / "pricing.json").write_text(model.model_dump_json(), encoding="utf-8")
    module.toolbox_probe = AsyncMock(return_value={"toolbox_tools": ["fixture"]})
    create = AsyncMock()
    module.AsyncAnthropicFoundry = MagicMock()
    client = module.AsyncAnthropicFoundry.return_value
    client.__aenter__.return_value = client
    client.messages.create = create
    return module, create


def response(stop, text):
    content = [SimpleNamespace(type="thinking", thinking="internal")]
    if text is not None:
        content.append(SimpleNamespace(type="text", text=text))
    return SimpleNamespace(stop_reason=stop, content=content, model="alias",
                           usage=SimpleNamespace(input_tokens=20, output_tokens=30))


@pytest.mark.parametrize(("stop", "text"), [
    ("max_tokens", None), ("max_tokens", "Only a partial answer"),
    ("end_turn", "   "), ("end_turn", None), ("pause_turn", "unfinished"),
])
@pytest.mark.parametrize("name", [MESSAGES, HARDENED])
async def test_no_finished_draft_for_incomplete_answers(monkeypatch, tmp_path, name, stop, text):
    module, create = runtime(monkeypatch, tmp_path, name)
    create.return_value = response(stop, text)
    if name == MESSAGES:
        with pytest.raises(RuntimeError, match=f"stop_reason={stop}"):
            await module.run_claude("Synthetic prompt", [])
    else:
        for prompt in ("Synthetic prompt", SWEEP):
            result = await module.handle_prompt(prompt)
            assert result["status"] == "incomplete" and result["stop_reason"] == stop
            assert "draft" not in result and "proposals" not in result
            assert result["output_tokens"] == 30 and result["claude_cost_usd"] > 0
            assert not result["money_moved"] and not result["released"]
    assert create.await_count == (1 if name == MESSAGES else 2)


@pytest.mark.parametrize(("family", "mode"), [
    ("haiku", {"type": "disabled"}), ("sonnet", {"type": "between_tools"}), ("opus", None),
])
@pytest.mark.parametrize("name", [MESSAGES, HARDENED])
async def test_completed_drafts_use_model_controls_and_total_caps(monkeypatch, tmp_path, name, family, mode):
    module, create = runtime(monkeypatch, tmp_path, name, family)
    create.return_value = response("end_turn", "Draft")
    if name == MESSAGES:
        result = await module.run_claude("Synthetic prompt", [])
        assert result == {"stop_reason": "end_turn", "text": "Draft"}
        cap = 2048
    else:
        settings = await module.handle_prompt("FSIWS_RUNTIME_CONFIG")
        cap = settings["max_output_tokens"]
        assert cap == 800 and not create.called
        for prompt, status in (("Synthetic prompt", "draft_for_human"), (SWEEP, "pending_human_review")):
            result = await module.handle_prompt(prompt)
            assert result["stop_reason"] == "end_turn" and result["draft"] == "Draft"
            assert result["status"] == status and result["money_moved"] is False
    assert module.AsyncAnthropicFoundry.call_args.kwargs["max_retries"] == 0
    for call in create.await_args_list:
        assert call.kwargs["model"] == "alias"
        assert call.kwargs.get("thinking") == mode and call.kwargs["max_tokens"] == cap


async def test_hosted_tool_use_continues_until_a_complete_answer(monkeypatch, tmp_path):
    module, create = runtime(monkeypatch, tmp_path, MESSAGES)
    tool = response("tool_use", None)
    tool.content.append(SimpleNamespace(type="tool_use", name="lookup_customer", id="call1",
                                        input={"customer_id": "CUS-4471"}))
    create.side_effect = [tool, response("end_turn", "Done")]
    assert (await module.run_claude("Synthetic prompt", []))["text"] == "Done"
    assert create.await_count == 2
    assert create.await_args.kwargs["messages"][-1]["content"][0]["tool_use_id"] == "call1"
    module.MAX_TOOL_TURNS = 1
    create.side_effect = [tool]
    with pytest.raises(RuntimeError, match="stop_reason=tool_use"):
        await module.run_claude("Synthetic prompt", [])
