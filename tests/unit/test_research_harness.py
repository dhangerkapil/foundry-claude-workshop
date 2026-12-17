"""Offline tests for the notebook 47 research harness (no model, no network)."""

from __future__ import annotations

import ast
import asyncio
import json

import pytest

from fsi_workshop import research_harness as rh


def test_portfolio_is_designed_with_three_breaches() -> None:
    assert rh.total_value() == 862_000
    breaches = {(b["clause"], b["subject"]): b["actual_pct"] for b in rh.mandate_breaches()}
    assert breaches == {("IPS-1", "NRVX"): 20.9, ("IPS-2", "Technology"): 30.6, ("IPS-3", "Cash"): 2.8}


def test_hhi_matches_the_skill_reference() -> None:
    assert rh.hhi_score([1, 1, 1, 1]) == (25, "Moderately diversified", 25.0)
    assert rh.hhi_score([5]) == (100, "Highly concentrated", 100.0)
    out = json.loads(rh.score_concentration())
    assert out["largest_ticker"] == "NRVX" and out["largest_weight_pct"] == 20.9
    assert out["band"] == "Well diversified" and out["score"] == 11
    with pytest.raises(ValueError):
        rh.hhi_score([1, 0])


def test_read_only_tools_cite_sources() -> None:
    assert "[IPS-1]" in rh.get_portfolio() and "MFG-C-10016" in rh.get_portfolio()
    assert rh.get_research_note("nrvx").startswith("[RN-101]")
    assert "No research note" in rh.get_research_note("ZZZ")
    assert rh.get_suitability_rule("WLT-4").startswith("[WLT-4] AI assistance")
    assert "WLT-5" in rh.get_suitability_rule("index")


def test_customer_comes_from_meridian_d01() -> None:
    assert rh.customer_name() == "Quentin Norland"


def test_skills_are_discovered_without_scripts() -> None:
    pytest.importorskip("agent_framework")
    from agent_framework import SkillsSourceContext

    provider = rh.skills_provider()
    skills = asyncio.run(provider._source.get_skills(SkillsSourceContext(agent=None)))  # noqa: SLF001
    names = sorted(s.frontmatter.name for s in skills)
    assert names == ["concentration-risk", "mandate-review"]
    for skill in skills:
        content = asyncio.run(skill.get_content())
        assert "<available_scripts />" in content or "<available_scripts/>" in content


def test_harness_tools_and_approval_boundary() -> None:
    pytest.importorskip("agent_framework")
    from agent_framework.foundry import AnthropicFoundryClient

    from fsi_workshop.budget import BudgetGuard
    from fsi_workshop.config import ModelSpec

    client = AnthropicFoundryClient(model="claude-haiku-5-5", base_url="https://example.invalid/anthropic/",
                                    azure_ad_token_provider=lambda: "offline-test")
    spec = ModelSpec(deployment="claude-haiku-5-5", model_id="claude-haiku-5-5")
    ledger = rh.HarnessLedger(guard=BudgetGuard(max_usd=0.01, label="47-test"), spec=spec)
    agent = rh.build_harness(client, ledger)
    tools = {t.name: t for t in agent.default_options["tools"]}
    assert set(tools) == {"get_portfolio", "score_concentration", "check_mandate", "get_research_note",
                          "get_suitability_rule", "propose_rebalance"}
    assert tools["propose_rebalance"].approval_mode == "always_require"
    assert all(tools[n].approval_mode == "never_require" for n in tools if n != "propose_rebalance")


def test_propose_rebalance_records_and_never_trades() -> None:
    pytest.importorskip("agent_framework")
    ledger = rh.HarnessLedger(guard=None, spec=None)
    fn = rh.make_propose_rebalance(ledger)
    out = asyncio.run(fn.invoke(arguments={"ticker": "nrvx", "action": "reduce", "target_weight_pct": 10.0,
                                           "rationale": "Cures [IPS-1] [IPS-2] [IPS-3]."}))
    text = out if isinstance(out, str) else " ".join(getattr(c, "text", "") or str(c) for c in out)
    assert "PRP-001" in text and "No order was placed" in text
    assert ledger.proposals[0]["status"] == "for_advisor_review"


async def test_request_cap_cell_stops_the_second_call(capsys, monkeypatch) -> None:
    """Exercise the shipped cell with real approval and budget middleware, offline."""
    pytest.importorskip("agent_framework")
    from agent_framework import ChatResponse, Content, Message
    from agent_framework.foundry import AnthropicFoundryClient

    from fsi_workshop.budget import BudgetGuard
    from fsi_workshop.config import ModelSpec

    model = ModelSpec(deployment="claude-haiku-5-5", model_id="claude-haiku-5-5")
    client = AnthropicFoundryClient(model=model.deployment, base_url="https://example.invalid/anthropic/",
                                    azure_ad_token_provider=lambda: "offline-test")
    calls = 0

    async def request_score(**kwargs):
        nonlocal calls
        calls += 1
        assert calls == 1, "The cap must stop the follow-up before it reaches the provider"
        call = Content.from_function_call("score-1", "score_concentration", arguments={})
        return ChatResponse(messages=[Message("assistant", [call])])

    monkeypatch.setattr(client, "_inner_get_response", request_score)
    path = rh.repo_root() / "13-agent-framework-and-workflows/47-harness-research-assistant.ipynb"
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    source, = ("".join(c["source"]) for c in cells if c["cell_type"] == "code" and "47-cap" in "".join(c["source"]))
    code = compile(source, str(path), "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    namespace = {"rh": rh, "BudgetGuard": BudgetGuard, "client": client, "model": model}
    await eval(code, namespace)  # noqa: S307 - only the local workshop cell selected above

    output = capsys.readouterr().out
    assert "MiddlewareFailure: [47-cap] request ceiling reached" in output
    assert "requests sent: 1" in output
    assert calls == namespace["capped"].guard.usage.requests == 1
