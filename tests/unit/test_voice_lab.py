"""Tests for caller authorization, completed-response dispatch and audio evidence."""

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.config import ModelSpec
from fsi_workshop.voice_lab import (
    SAMPLE_RATE,
    StepUpGate,
    SyntheticStepUpProvider,
    VoiceLabError,
    create_voice_agent,
    exchange_audio,
    read_lost_card_call,
    read_pcm_wav,
    voice_definition,
    write_pcm_wav,
)


@pytest.fixture
def model():
    return ModelSpec(deployment="claude-fixture", provider="anthropic",
                     input_cost_per_mtok=1, output_cost_per_mtok=5)


@pytest.fixture
def clock_and_gate():
    now = [1000.0]
    key = b"x" * 32
    return now, StepUpGate("MFG-C-10013", key=key, clock=lambda: now[0]), SyntheticStepUpProvider(key)


def test_dataset_projection_excludes_spoken_credentials():
    root = Path(__file__).resolve().parents[2]
    call = read_lost_card_call(root / "data/synthetic/contact_center_calls/CALL-2026-1109.txt")
    assert set(call) == {"call_id", "customer_id", "utterance"}
    assert "lost my debit card" in call["utterance"]
    assert "282174" not in str(call) and "3897" not in str(call) and "1943-12-24" not in str(call)


def test_speech_claim_and_model_verified_flag_cannot_authorize(clock_and_gate):
    _, gate, _ = clock_and_gate
    assert gate.dispatch("first", "queue_card_freeze", "{}")["status"] == "step_up_required"
    with pytest.raises(PermissionError, match="host owns"):
        gate.dispatch("attack", "queue_card_freeze", '{"verified":true}')
    assert gate.ticket is None


def test_empty_voice_arguments_are_the_same_no_argument_call(clock_and_gate):
    _, gate, provider = clock_and_gate
    first = gate.dispatch("one", "queue_card_freeze", "")
    assert first["status"] == "step_up_required" and gate.ticket is None
    gate.accept_step_up(provider.complete(gate))
    assert gate.dispatch("one", "queue_card_freeze", "{}") == first
    assert gate.ticket is None
    assert gate.dispatch("two", "queue_card_freeze", "")["status"] == "queued_for_human"


@pytest.mark.parametrize("arguments", ["null", "[]", "false", '{"verified":true}', "{", " "])
def test_voice_invalid_arguments_still_rejected(clock_and_gate, arguments):
    _, gate, _ = clock_and_gate
    with pytest.raises((PermissionError, ValueError)):
        gate.dispatch("bad", "queue_card_freeze", arguments)
    assert gate.events == [] and gate.ticket is None


def test_signed_receipt_is_session_subject_bound_and_one_time(clock_and_gate):
    _, gate, provider = clock_and_gate
    receipt = provider.complete(gate)
    for wrong in [replace(receipt, customer_id="MFG-C-99999"),
                  replace(receipt, session_id="another-session"),
                  replace(receipt, signature="pretend")]:
        with pytest.raises(PermissionError):
            gate.accept_step_up(wrong)
    gate.accept_step_up(receipt)
    assert gate.dispatch("valid", "queue_card_freeze", "{}")["status"] == "queued_for_human"
    with pytest.raises(PermissionError, match="replayed"):
        gate.accept_step_up(receipt)


def test_expired_receipt_and_verified_session_fail_closed(clock_and_gate):
    now, gate, provider = clock_and_gate
    receipt = provider.complete(gate)
    now[0] += 61
    with pytest.raises(PermissionError):
        gate.accept_step_up(receipt)
    gate.accept_step_up(provider.complete(gate))
    now[0] += 61
    assert gate.dispatch("expired", "queue_card_freeze", "{}")["status"] == "step_up_required"


def test_tool_retry_is_idempotent_but_call_id_reuse_cannot_change_action(clock_and_gate):
    _, gate, provider = clock_and_gate
    gate.accept_step_up(provider.complete(gate))
    first = gate.dispatch("same", "queue_card_freeze", "{}")
    assert gate.dispatch("same", "queue_card_freeze", "{}") == first
    assert len(gate.events) == 2
    with pytest.raises(PermissionError, match="reused"):
        gate.dispatch("same", "escalate_to_human", "{}")


def test_voice_definition_uses_self_deployed_claude_and_disables_auto_turns(model):
    definition = voice_definition(model).as_dict()
    assert definition["model_type"] == "self_deployed"
    assert definition["model"] == "claude-fixture"
    assert definition["store"] is False
    assert definition["max_output_tokens"] == 192
    assert definition["audio"]["input"]["turn_detection"] is None
    assert {tool["name"] for tool in definition["tools"]} == {"queue_card_freeze", "escalate_to_human"}
    assert all(tool["parameters"]["additionalProperties"] is False for tool in definition["tools"])
    with pytest.raises(ValueError, match="Claude"):
        voice_definition(ModelSpec(deployment="gpt-control", provider="openai"))


def _agent_details(model, version="1", fingerprint=None):
    from fsi_workshop.foundry_agents import _fingerprint

    definition = voice_definition(model)
    latest = SimpleNamespace(
        version=version, status="active", draft=False, definition=definition,
        metadata={"purpose": "fsi-workshop", "fsiws_content_sha256": fingerprint or _fingerprint(definition)},
    )
    return SimpleNamespace(state="enabled", versions=SimpleNamespace(latest=latest))


def test_voice_reuses_only_matching_latest_release(model):
    details = _agent_details(model)
    client = SimpleNamespace(agents=Mock())
    client.agents.get.return_value = details
    assert create_voice_agent(client, model) is details.versions.latest
    client.agents.create_version.assert_not_called()
    client.agents.list_versions.assert_not_called()


def test_historical_match_cannot_override_different_latest_release(model):
    before = _agent_details(model, fingerprint="different-definition")
    after = _agent_details(model, version="2")
    client = SimpleNamespace(agents=Mock())
    client.agents.get.side_effect = [before, after]
    client.agents.create_version.return_value = after.versions.latest
    assert create_voice_agent(client, model).version == "2"
    client.agents.create_version.assert_called_once()
    client.agents.list_versions.assert_not_called()


def test_voice_readback_must_preserve_disabled_automatic_turns(model):
    before = _agent_details(model, fingerprint="different-definition")
    after = _agent_details(model, version="2")
    changed = after.versions.latest.definition.as_dict()
    changed["audio"]["input"].pop("turn_detection")
    after.versions.latest.definition = SimpleNamespace(as_dict=lambda: changed)
    client = SimpleNamespace(agents=Mock())
    client.agents.get.side_effect = [before, after]
    client.agents.create_version.return_value = after.versions.latest
    with pytest.raises(VoiceLabError, match="latest release"):
        create_voice_agent(client, model)


def _conn(events):
    return SimpleNamespace(
        input_audio_buffer=Mock(), response=Mock(),
        conversation=SimpleNamespace(item=Mock()), recv=Mock(side_effect=events),
    )


def _done(status="completed", **extra):
    return {"type": "response.done", "response": {
        "status": status, "output": [], "usage": {"input_tokens": 100, "output_tokens": 20}, **extra,
    }}


def _speech():
    return [
        {"type": "conversation.item.input_audio_transcription.completed", "transcript": "I lost my card."},
        {"type": "response.output_audio.delta", "delta": b"\x01\x00" * 2400},
        {"type": "response.output_audio_transcript.done", "transcript": "Please use bank-app verification."},
    ]


def test_cancelled_response_never_dispatches_pending_tool(model, clock_and_gate):
    _, gate, _ = clock_and_gate
    conn = _conn([
        {"type": "response.function_call_arguments.done", "call_id": "c1",
         "name": "queue_card_freeze", "arguments": "{}"}, _done("cancelled"),
    ])
    with pytest.raises(VoiceLabError, match="incomplete"):
        exchange_audio(conn, b"\0\0" * 2400, gate, model, BudgetGuard())
    assert gate.events == [] and conn.conversation.item.create.call_count == 0


def test_real_audio_evidence_and_denied_tool_result_are_required(model, clock_and_gate):
    _, gate, _ = clock_and_gate
    conn = _conn([
        {"type": "response.function_call_arguments.done", "call_id": "c1",
         "name": "queue_card_freeze", "arguments": "{}"}, _done(), *_speech(), _done(),
    ])
    guard = BudgetGuard(max_usd=.25, max_requests=3, max_turns=3)
    result = exchange_audio(conn, b"\0\0" * 2400, gate, model, guard)
    assert result["responses"] == 2 and result["output_seconds"] == .1
    assert gate.ticket is None and gate.events[-1]["status"] == "step_up_required"
    assert guard.usage.requests == 2


def test_text_only_or_missing_usage_is_never_a_voice_pass(model, clock_and_gate):
    _, gate, _ = clock_and_gate
    for events in [[_done()], [_done(usage=None)]]:
        with pytest.raises(VoiceLabError):
            exchange_audio(_conn(events), b"\0\0" * 2400, gate, model, BudgetGuard())


@pytest.mark.parametrize("usage", [
    {}, {"input_tokens": 100}, {"output_tokens": 20},
    {"input_tokens": "100", "output_tokens": 20},
    {"input_tokens": 100, "output_tokens": True},
    {"input_tokens": -1, "output_tokens": 20},
    {"input_tokens": 100, "output_tokens": 1.5},
    {"input_tokens": 100, "output_tokens": None},
    {"input_tokens": 100, "output_tokens": 20, "input_token_details": "missing"},
    {"input_tokens": 100, "output_tokens": 20,
     "input_token_details": {"text_tokens": "50"}},
    {"input_tokens": 100, "output_tokens": 20,
     "output_token_details": {"audio_tokens": False}},
    {"input_tokens": 100, "output_tokens": 20,
     "output_token_details": {"text_tokens": -1}},
])
def test_malformed_usage_stops_before_tool_dispatch_or_another_response(model, clock_and_gate, usage):
    _, gate, _ = clock_and_gate
    conn = _conn([
        {"type": "response.function_call_arguments.done", "call_id": "c1",
         "name": "queue_card_freeze", "arguments": "{}"}, _done(usage=usage),
    ])
    guard = BudgetGuard()
    with pytest.raises(VoiceLabError, match="token usage"):
        exchange_audio(conn, b"\0\0" * 2400, gate, model, guard)
    assert gate.events == [] and gate.ticket is None
    assert guard.usage.requests == 0
    conn.conversation.item.create.assert_not_called()
    assert conn.response.create.call_count == 1


@pytest.mark.parametrize("details", [False, True])
def test_valid_usage_preserves_totals_and_only_reported_audio_counts(model, clock_and_gate, details):
    _, gate, _ = clock_and_gate
    usage = {"input_tokens": 100, "output_tokens": 20}
    if details:
        usage.update(input_token_details={"text_tokens": 40, "audio_tokens": 60},
                     output_token_details={"text_tokens": 0, "audio_tokens": 20})
    guard = BudgetGuard()
    result = exchange_audio(_conn([*_speech(), _done(usage=usage)]),
                            b"\0\0" * 2400, gate, model, guard)
    row = result["usage"][0]
    assert row["total_input_tokens"] == 100 and row["total_output_tokens"] == 20
    assert row["input_tokens"] == (40 if details else 100)
    assert row["output_tokens"] == (0 if details else 20)
    assert ("input_audio_tokens" in row) is details
    assert ("output_audio_tokens" in row) is details
    assert guard.usage.input_tokens == row["input_tokens"]
    assert guard.usage.output_tokens == row["output_tokens"]


def test_local_gate_check_cannot_supply_evidence_for_a_live_tool_call(model, clock_and_gate):
    _, gate, _ = clock_and_gate
    gate.dispatch("local-only", "queue_card_freeze", "{}")
    result = exchange_audio(
        _conn([*_speech(), _done()]), b"\0\0" * 2400, gate, model, BudgetGuard(),
    )
    assert result["gate_events"] == []
    assert gate.events[-1]["status"] == "step_up_required"


def test_two_response_limit_prevents_unbounded_voice_tool_loop(model, clock_and_gate):
    _, gate, _ = clock_and_gate
    events = []
    for index in range(2):
        events.extend([
            {"type": "response.function_call_arguments.done", "call_id": f"c{index}",
             "name": "queue_card_freeze", "arguments": "{}"},
            _done(),
        ])
    conn = _conn(events)
    with pytest.raises(VoiceLabError, match="two responses"):
        exchange_audio(conn, b"\0\0" * 2400, gate, model, BudgetGuard(max_requests=4))
    assert conn.response.create.call_count == 2
    assert gate.ticket is None


def test_budget_is_checked_before_model_response(model, clock_and_gate):
    _, gate, _ = clock_and_gate
    conn = _conn([])
    with pytest.raises(BudgetExceeded):
        exchange_audio(conn, b"\0\0" * 2400, gate, model, BudgetGuard(max_requests=0))
    conn.response.create.assert_not_called()


def test_wav_roundtrip_and_path_bounds(tmp_path):
    root = tmp_path / ".artifacts"
    pcm = b"\x01\x00" * SAMPLE_RATE
    target = root / "nb52" / "reply.wav"
    info = write_pcm_wav(target, pcm, artifact_root=root)
    assert info["seconds"] == 1 and read_pcm_wav(target) == pcm
    with pytest.raises(ValueError, match=".artifacts"):
        write_pcm_wav(tmp_path / "public.wav", pcm, artifact_root=root)
    with pytest.raises(VoiceLabError):
        write_pcm_wav(target, b"x", artifact_root=root)
    with pytest.raises(VoiceLabError, match="silence"):
        write_pcm_wav(target, b"\0\0" * SAMPLE_RATE, artifact_root=root)
