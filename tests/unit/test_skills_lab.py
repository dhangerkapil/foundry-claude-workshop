"""Safety boundaries and version pins for notebook 39; no Azure calls."""

from types import SimpleNamespace

import pytest

from fsi_workshop import skills_lab as lab
from fsi_workshop.foundry_agents import SkillProvisioningError


def test_revisions_change_content_without_changing_skill_identity():
    first, second = lab.procedures(1), lab.procedures(2)
    assert [p.name for p in first] == [p.name for p in second]
    assert all(a.sha256 != b.sha256 for a, b in zip(first, second, strict=True))
    assert all("DRAFT FOR HUMAN REVIEW" in p.instructions for p in first + second)
    with pytest.raises(ValueError, match="revision"):
        lab.procedures(3)


def test_evidence_excludes_inline_answers_and_protected_demographics():
    cases = lab.scenario_inputs()
    assert set(cases) == {lab.CREDIT_SKILL, lab.SAR_SKILL}
    assert cases[lab.CREDIT_SKILL]["application_id"] == "LP-2026-0001"
    assert cases[lab.SAR_SKILL]["alert_id"] == "AML-2026-5001"
    assert "expected" not in cases[lab.SAR_SKILL]
    assert "applicant" not in cases[lab.CREDIT_SKILL]
    assert all(case["synthetic"] for case in cases.values())


def test_publish_uses_existing_helper_and_captures_actual_versions(monkeypatch):
    captured = []
    client = object()

    def create(name, **kwargs):
        captured.append((name, kwargs))
        return SimpleNamespace(version=str(10 + len(captured)))

    monkeypatch.setattr(lab, "create_skill", create)
    assert lab.publish_procedures(client) == {lab.CREDIT_SKILL: "11", lab.SAR_SKILL: "12"}
    assert all(kwargs["client"] is client for _, kwargs in captured)
    assert all(kwargs["wait_seconds"] == 30 for _, kwargs in captured)


def test_storage_failure_stops_before_an_unrelated_skill_or_toolbox(monkeypatch):
    attempted = []

    def fail(name, **kwargs):
        attempted.append(name)
        raise SkillProvisioningError("Skill upload forbidden (403)")

    monkeypatch.setattr(lab, "create_skill", fail)
    with pytest.raises(SkillProvisioningError, match="403"):
        lab.publish_procedures(object())
    assert attempted == [lab.CREDIT_SKILL]


@pytest.mark.parametrize("versions", [
    {lab.CREDIT_SKILL: "1"},
    {lab.CREDIT_SKILL: "@latest", lab.SAR_SKILL: "1"},
    {lab.CREDIT_SKILL: "", lab.SAR_SKILL: "1"},
    {lab.CREDIT_SKILL: "latest", lab.SAR_SKILL: "1"},
    {lab.CREDIT_SKILL: "0", lab.SAR_SKILL: "1"},
])
def test_toolbox_rejects_incomplete_or_moving_skill_pins(versions):
    with pytest.raises(ValueError):
        lab.stage_skill_toolbox(object(), versions)


def test_toolbox_stages_immutable_references_without_promoting(monkeypatch):
    captured = {}

    def stage(name, **kwargs):
        captured.update(kwargs)
        assert name == lab.SKILLS_TOOLBOX
        return SimpleNamespace(version="7")

    monkeypatch.setattr(lab, "create_toolbox", stage)
    assert lab.stage_skill_toolbox(
        object(), {lab.CREDIT_SKILL: "3", lab.SAR_SKILL: "2"},
    ) == "7"
    assert captured["make_default"] is False
    assert captured["tools"] == []
    assert [(ref.name, ref.version) for ref in captured["skills"]] == [
        (lab.CREDIT_SKILL, "3"), (lab.SAR_SKILL, "2"),
    ]


def test_verify_pins_rejects_changed_versions_extra_tools_or_duplicate_refs():
    pins = {lab.CREDIT_SKILL: "3", lab.SAR_SKILL: "4"}
    refs = [SimpleNamespace(name=k, version=v) for k, v in pins.items()]
    stored = SimpleNamespace(version="7", skills=refs, tools=[])
    client = SimpleNamespace(toolboxes=SimpleNamespace(get_version=lambda *_: stored))
    lab.verify_toolbox_pins(client, "7", pins)
    for tools, versions in ((["other"], refs), ([], refs * 2), ([], refs[:1])):
        stored.tools, stored.skills = tools, versions
        with pytest.raises(RuntimeError, match="before promotion"):
            lab.verify_toolbox_pins(client, "7", pins)
    stored.skills = refs
    with pytest.raises(RuntimeError, match="before promotion"):
        lab.verify_toolbox_pins(client, "7", {**pins, lab.CREDIT_SKILL: "4"})


TURNS = [{"input_tokens": 150, "output_tokens": 40,
          "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "stop_reason": "end_turn"}]


def response(*, requested_skill=lab.CREDIT_SKILL, failed=False, approval=False, loaded=True):
    contents = [SimpleNamespace(
        type="function_call", name="load_skill", call_id="call-1",
        arguments={"skill_name": requested_skill},
    )]
    if loaded:
        contents.append(SimpleNamespace(
            type="function_result", call_id="call-1", result=lab.procedures(2)[0].instructions,
            exception="MCP resources/read failed" if failed else None,
        ))
    return SimpleNamespace(
        messages=[SimpleNamespace(contents=contents)],
        text="DRAFT FOR HUMAN REVIEW: evidence is incomplete.",
        user_input_requests=[object()] if approval else [],
        usage_details={"input_token_count": 150, "output_token_count": 40},
    )


def test_summary_requires_successful_matching_skill_load():
    result = lab.summarize_response(response(), expected_skill=lab.CREDIT_SKILL, turns=TURNS)
    assert result["loaded"] is True
    assert result["input_tokens"] == 150
    assert result["procedure_sha256"] == lab.procedures(2)[0].sha256
    for wrong in (lab.procedures(1)[0].instructions, lab.procedures(2)[1].instructions, "DRAFT FOR HUMAN REVIEW"):
        mismatched = response()
        mismatched.messages[0].contents[1].result = wrong
        with pytest.raises(RuntimeError, match="No successful MCP"):
            lab.summarize_response(mismatched, expected_skill=lab.CREDIT_SKILL, turns=TURNS)
    for bad in (response(loaded=False), response(failed=True), response(requested_skill=lab.SAR_SKILL)):
        with pytest.raises(RuntimeError, match="No successful MCP"):
            lab.summarize_response(bad, expected_skill=lab.CREDIT_SKILL, turns=TURNS)


def test_unapproved_script_or_unlabelled_draft_is_not_success():
    with pytest.raises(RuntimeError, match="approval"):
        lab.summarize_response(response(approval=True), expected_skill=lab.CREDIT_SKILL, turns=TURNS)
    bad = response()
    bad.text = "Application approved"
    with pytest.raises(RuntimeError, match="human-review label"):
        lab.summarize_response(bad, expected_skill=lab.CREDIT_SKILL, turns=TURNS)


@pytest.mark.parametrize("reason", ["max_tokens", "tool_use", "refusal", None])
async def test_label_alone_cannot_make_a_truncated_or_unfinished_draft_pass(reason):
    from unittest.mock import AsyncMock

    turns = []
    body = {"usage": {"input_tokens": 2568, "output_tokens": 600}, "stop_reason": reason}
    await lab.record_turn(SimpleNamespace(status_code=200, aread=AsyncMock(), json=lambda: body), turns=turns)
    with pytest.raises(RuntimeError, match="Incomplete draft"):
        lab.summarize_response(response(), expected_skill=lab.CREDIT_SKILL, turns=turns)


async def test_credit_draft_at_600_tokens_without_label_reports_the_failed_check(monkeypatch):
    """Reconstruct the failed credit turn without contacting Foundry or a model."""
    import asyncio
    from contextlib import nullcontext
    from unittest.mock import AsyncMock, Mock

    import agent_framework
    import agent_framework.foundry
    import anthropic
    import mcp

    from fsi_workshop import auth, clients, config

    model = SimpleNamespace(deployment="claude-sonnet-5-5", input_cost_per_mtok=2, output_cost_per_mtok=10)
    cfg = SimpleNamespace(foundry=object(), role=lambda _: model)
    monkeypatch.setattr(config, "get_config", lambda: (None, cfg))
    monkeypatch.setattr(auth, "get_credential", Mock())
    monkeypatch.setattr(lab, "toolbox_mcp_url", Mock(return_value="https://example.invalid/mcp"))
    http = Mock(side_effect=lambda **kwargs: kwargs["event_hooks"]["response"][0])
    monkeypatch.setattr(anthropic, "DefaultAsyncHttpxClient", http)
    monkeypatch.setattr(clients, "build_async_client", Mock(return_value=nullcontext(object())))
    monkeypatch.setattr("fsi_workshop.toolbox_lab.RefreshingMcpCredential", Mock(return_value=AsyncMock()))
    monkeypatch.setattr(agent_framework.foundry, "FoundryToolbox",
                        Mock(return_value=Mock(close=AsyncMock())))
    monkeypatch.setattr(agent_framework.foundry, "AnthropicFoundryClient", Mock())
    # The transport exits through a task group. A failure inside it would be
    # wrapped in an ExceptionGroup instead of surfacing the draft error.
    monkeypatch.setattr(mcp, "Client", Mock(return_value=asyncio.TaskGroup()))
    for name in ("SkillsProvider", "MCPSkillsSource", "ToolApprovalMiddleware"):
        monkeypatch.setattr(agent_framework, name, Mock())
    reply = response()
    reply.text = "Evidence incomplete"

    async def run(*args, **kwargs):
        approve = agent_framework.ToolApprovalMiddleware.call_args.kwargs["auto_approval_rules"][0]
        assert approve(reply.messages[0].contents[0])
        record = http.call_args.kwargs["event_hooks"]["response"][0]
        for inputs, outputs, stop in ((2129, 74, "tool_use"), (2568, 600, "max_tokens")):
            data = {"usage": {"input_tokens": inputs, "output_tokens": outputs}, "stop_reason": stop}
            await record(SimpleNamespace(status_code=200, aread=AsyncMock(), json=lambda d=data: d))
        return reply

    agent = Mock(return_value=nullcontext(Mock(run=run)))
    monkeypatch.setattr(agent_framework, "Agent", agent)
    with pytest.raises(RuntimeError, match="human-review label"):
        await lab.draft_with_mcp_skill(lab.CREDIT_SKILL, {"synthetic": True})
    instructions = agent.call_args.kwargs["instructions"]
    assert "exact first line:\nDRAFT FOR HUMAN REVIEW\n" in instructions
    assert "under 100 words" in instructions


def test_missing_usage_is_not_reported_as_zero_cost():
    missing = response()
    missing.usage_details = None
    with pytest.raises(RuntimeError, match="omitted token usage"):
        lab.summarize_response(missing, expected_skill=lab.CREDIT_SKILL, turns=[])


async def test_approval_resume_needs_same_id_and_counts_both_turns():
    from unittest.mock import AsyncMock

    turns = []
    first = {"input_tokens": 50, "output_tokens": 10, "cache_read_input_tokens": 14}
    for usage, reason in ((first, "tool_use"), (TURNS[0], "end_turn")):
        body = {"usage": usage, "stop_reason": reason}
        reply = SimpleNamespace(status_code=200, aread=AsyncMock(), json=lambda b=body: b)
        await lab.record_turn(reply, turns=turns)
    resumed = response()
    resumed.messages[0].contents.pop(0)  # Middleware returns only the function result and final answer.
    result = lab.summarize_response(resumed, expected_skill=lab.CREDIT_SKILL, turns=turns,
                                    approved_ids=frozenset({"call-1"}))
    assert (result["turns"], result["input_tokens"], result["output_tokens"]) == (2, 200, 50)
    assert result["cache_read_tokens"] == 14
    with pytest.raises(RuntimeError, match="No successful MCP"):
        lab.summarize_response(resumed, expected_skill=lab.CREDIT_SKILL, turns=turns,
                               approved_ids=frozenset({"another-id"}))
    for usage in ({}, {"input_tokens": None, "output_tokens": 20}, {"input_tokens": 12, "output_tokens": -1}):
        reply = SimpleNamespace(status_code=200, aread=AsyncMock(), json=lambda u=usage: {"usage": u})
        with pytest.raises(RuntimeError, match="invalid token usage"):
            await lab.record_turn(reply, turns=turns)
    assert len(turns) == 2


def test_injected_skill_text_cannot_expand_application_approval():
    call = SimpleNamespace(
        type="function_call", hosted=False, name="load_skill",
        arguments={"skill_name": lab.CREDIT_SKILL},
    )
    assert lab.approve_procedure_read(call, skill_name=lab.CREDIT_SKILL)
    # A malicious returned skill may ask the model to run a script, load another
    # skill, or add an approval override. None changes this application boundary.
    for name, arguments in (
        ("run_skill_script", {"skill_name": lab.CREDIT_SKILL, "script_name": "approve.py"}),
        ("load_skill", {"skill_name": "attacker-procedure"}),
        ("load_skill", {"skill_name": lab.CREDIT_SKILL, "approved": True}),
        ("read_skill_resource", {"skill_name": lab.CREDIT_SKILL, "resource_name": "../../secret"}),
        ("submit_credit_decision", {"decision": "approved"}),
    ):
        call.name, call.arguments = name, arguments
        assert not lab.approve_procedure_read(call, skill_name=lab.CREDIT_SKILL)
    call.name = "load_skill"
    call.arguments = {"skill_name": lab.CREDIT_SKILL}
    call.hosted = True
    assert not lab.approve_procedure_read(call, skill_name=lab.CREDIT_SKILL)
    call.hosted = False
    call.arguments = "not JSON"
    assert not lab.approve_procedure_read(call, skill_name=lab.CREDIT_SKILL)


async def test_unknown_skill_or_real_data_rejected_before_any_inference():
    # The callable's validation happens before credentials or network sessions.
    with pytest.raises(ValueError, match="Unknown"):
        await lab.draft_with_mcp_skill("untrusted-skill", {"synthetic": True})
    with pytest.raises(ValueError, match="synthetic"):
        await lab.draft_with_mcp_skill(lab.CREDIT_SKILL, {"synthetic": False})
    with pytest.raises(ValueError, match="bound"):
        await lab.draft_with_mcp_skill(lab.CREDIT_SKILL, {"synthetic": True, "text": "x" * 12_001})
