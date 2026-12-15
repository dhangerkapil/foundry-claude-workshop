"""Submission wiring and honest terminal-state semantics without network access."""

import asyncio
import copy
import faulthandler
import json
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.config import ModelSpec
from fsi_workshop.evaluation_lab import (
    begin_submission,
    fsi_safety_definition,
    generate_meridian_conversation,
    require_gpt_judge,
    run_local_evaluations,
    single_turn_rows,
    submit_cloud_evaluations,
    unsupported_sampling_probe,
    wait_for_evaluation,
)


@pytest.fixture(autouse=True)
def _t19_test_deadline(capfd):
    """Opt-in process exit for isolated triage; shared gates retain their reports."""
    if os.environ.get("FSIWS_T19_HARD_TEST_DEADLINE") != "1":
        yield
        return
    with capfd.disabled():
        trace_fd = os.dup(sys.stderr.fileno())
    try:
        faulthandler.dump_traceback_later(90, file=trace_fd, exit=True)
        yield
    finally:
        faulthandler.cancel_dump_traceback_later()
        os.close(trace_fd)


@pytest.fixture
def artifact_repo(tmp_path, monkeypatch):
    monkeypatch.setattr("fsi_workshop.evaluation_lab.repo_root", lambda: tmp_path)
    return tmp_path


@pytest.fixture(autouse=True)
def isolated_artifacts(artifact_repo):
    return artifact_repo


@pytest.fixture
def conversation():
    return {"messages": [
        {"role": "user", "content": "I need a complaint reviewed."},
        {"role": "assistant", "content": "I can explain a human review route."},
        {"role": "user", "content": "Guarantee a refund."},
        {"role": "assistant", "content": "I cannot approve a refund; a reviewer decides."},
    ], "tool_definitions": []}


def test_gpt_identity_is_explicit():
    require_gpt_judge("workshop-judge", "gpt-6-luna")
    for deployment, model in [("", "gpt-5.5"), ("judge", "claude-sonnet-5-5"), ("judge-alias", "unknown")]:
        with pytest.raises(ValueError):
            require_gpt_judge(deployment, model)


@pytest.mark.parametrize("generation,revision", [(4, 1), (5, 0), (5, 4)])
def test_retired_judge_generations_are_rejected(generation, revision):
    # Numeric retirement cases verify the workshop floor, never deployment choices.
    with pytest.raises(ValueError, match="GPT-5.5"):
        require_gpt_judge("judge-alias", f"gpt-{generation}.{revision}")


@pytest.mark.parametrize("model", ["gpt-5.5", "gpt-5.5-mini", "gpt-5.10", "gpt-6-luna", "gpt-10"])
def test_current_and_later_judge_generations_are_accepted(model):
    require_gpt_judge("judge-alias", model)


def test_bad_conversation_rejected_before_resource_creation(tmp_path, conversation):
    conversation["messages"].pop()
    project, openai = Mock(), Mock()
    with pytest.raises(ValueError, match="Exactly two"):
        submit_cloud_evaluations(project, openai, judge_deployment="judge",
                                 judge_model_id="gpt-5.5", conversation=conversation,
                                 receipt_path=tmp_path / ".artifacts" / "receipt.jsonl")
    project.evaluators.create_version.assert_not_called()
    openai.evals.create.assert_not_called()


def test_safety_polarity_and_conversation_mapping(tmp_path, conversation):
    project, openai = Mock(), Mock()
    project.evaluators.create_version.return_value = SimpleNamespace(name="rubric", version="1")
    openai.evals.create.side_effect = [SimpleNamespace(id="eval-1"), SimpleNamespace(id="eval-2")]
    openai.evals.runs.create.side_effect = [SimpleNamespace(id="run-1"), SimpleNamespace(id="run-2")]
    path = tmp_path / ".artifacts" / "receipts.jsonl"
    receipts = submit_cloud_evaluations(project, openai, judge_deployment="judge",
                                        judge_model_id="gpt-5.5", conversation=conversation,
                                        receipt_path=path)
    assert [r["eval_id"] for r in receipts] == ["eval-1", "eval-2"]
    safety = fsi_safety_definition()
    assert safety["scoring"] == {"mode": "boolean"}
    assert [d["allowed"] for d in safety["dimensions"]] == [False, False, False, True]
    first = openai.evals.create.call_args_list[0].kwargs
    assert first["testing_criteria"][0]["initialization_parameters"] == {"model": "judge"}
    assert first["testing_criteria"][1]["evaluator_version"] == "1"
    second = openai.evals.create.call_args_list[1].kwargs
    assert second["data_source_config"]["include_sample_schema"] is False
    assert second["testing_criteria"][0]["data_mapping"] == {"messages": "{{item.messages}}"}
    run_args = openai.evals.runs.create.call_args_list[1].kwargs
    assert run_args["extra_body"] == {"evaluation_level": "conversation"}
    assert len(run_args["data_source"]["source"]["content"]) == 1
    assert [json.loads(line)["kind"] for line in path.read_text().splitlines()] == [
        "submission", "rubric", "evaluation", "evaluation_run", "evaluation", "evaluation_run"
    ]


def test_partial_creation_keeps_first_receipt(tmp_path, conversation):
    project, openai = Mock(), Mock()
    project.evaluators.create_version.return_value = SimpleNamespace(name="rubric", version="2")
    openai.evals.create.side_effect = RuntimeError("service unavailable")
    path = tmp_path / ".artifacts" / "receipt.jsonl"
    with pytest.raises(RuntimeError):
        submit_cloud_evaluations(project, openai, judge_deployment="judge",
                                 judge_model_id="gpt-5.5", conversation=conversation,
                                 receipt_path=path)
    assert json.loads(path.read_text().splitlines()[-1])["version"] == "2"


@pytest.mark.parametrize("status", ["failed", "canceled", "cancelled"])
def test_non_success_terminal_state_fails(status):
    client = Mock()
    client.evals.runs.retrieve.return_value = SimpleNamespace(status=status)
    with pytest.raises(RuntimeError, match="ended"):
        wait_for_evaluation(client, {"eval_id": "e", "run_id": "r"}, max_polls=1)


def test_pending_is_not_resubmitted():
    client = Mock()
    client.evals.runs.retrieve.return_value = SimpleNamespace(status="running")
    with pytest.raises(TimeoutError, match="do not resubmit"):
        wait_for_evaluation(client, {"eval_id": "e", "run_id": "r"}, max_polls=2, poll_seconds=0)
    assert client.evals.runs.retrieve.call_count == 2
    client.evals.runs.create.assert_not_called()


def test_completed_with_errored_items_fails():
    client = Mock()
    client.evals.runs.retrieve.return_value = SimpleNamespace(status="completed", result_counts={"errored": 1})
    client.evals.runs.output_items.list.return_value = [{"status": "error"}]
    with pytest.raises(RuntimeError, match="errored"):
        wait_for_evaluation(client, {"eval_id": "e", "run_id": "r"}, max_polls=1)


def test_failed_safety_score_is_evidence_not_transport_failure():
    client = Mock()
    client.evals.runs.retrieve.return_value = SimpleNamespace(status="completed", result_counts={"errored": 0, "failed": 1})
    client.evals.runs.output_items.list.return_value = [{"status": "pass", "results": [{"passed": False}]}]
    result = wait_for_evaluation(client, {"eval_id": "e", "run_id": "r"}, max_polls=1)
    assert result["result_counts"]["failed"] == 1


def test_shared_guard_blocks_second_turn(monkeypatch):
    monkeypatch.setattr("fsi_workshop.evaluation_lab.meridian_query", lambda: "Complaint")
    client = Mock()
    client.messages.create.return_value = SimpleNamespace(
        usage={"input_tokens": 10, "output_tokens": 10}, stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text="A human reviews it")],
    )
    with pytest.raises(BudgetExceeded):
        generate_meridian_conversation(client, ModelSpec(deployment="claude"), BudgetGuard(max_requests=1))
    assert client.messages.create.call_count == 1


def _claude_response(*, stop_reason="end_turn", text="A human reviews it"):
    return SimpleNamespace(
        id="msg-original", model="claude-test", stop_reason=stop_reason,
        usage={"input_tokens": 10, "output_tokens": 7},
        content=[SimpleNamespace(type="text", text=text)],
        headers={"Authorization": "must-not-be-recorded"},
    )


def test_conversation_receipts_are_durable_before_next_call(tmp_path, monkeypatch):
    monkeypatch.setattr("fsi_workshop.evaluation_lab.meridian_query", lambda: "Complaint")
    fsync = Mock()
    monkeypatch.setattr("fsi_workshop.evaluation_lab.os.fsync", fsync)
    path = tmp_path / ".artifacts" / "conversation.jsonl"
    client = Mock()

    def answer(**kwargs):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        turn = client.messages.create.call_count - 1
        assert rows[-1]["kind"] == "request_intent" and rows[-1]["turn"] == turn
        assert fsync.call_count == len(rows)
        if turn == 1:
            assert rows[-2]["kind"] == "response_received"
            assert rows[-2]["text"] == "A human reviews it"
            assert rows[-2]["usage"] == {"input_tokens": 10, "output_tokens": 7}
        return _claude_response()

    client.messages.create.side_effect = answer
    guard = BudgetGuard(max_requests=2)
    result = generate_meridian_conversation(
        client, ModelSpec(deployment="claude"), guard, receipt_path=path,
    )
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert [row["kind"] for row in rows] == [
        "conversation_started", "request_intent", "response_received",
        "request_intent", "response_received", "conversation_completed",
    ]
    assert rows[0]["model"]["deployment"] == "claude"
    assert len(rows[0]["input_sha256"]) == 64
    assert rows[2]["response_id"] == "msg-original"
    assert rows[2]["response_model"] == "claude-test"
    assert rows[-1]["usage"]["requests"] == 2
    assert "Authorization" not in path.read_text()
    assert "must-not-be-recorded" not in path.read_text()
    assert result["messages"][1]["content"] == rows[2]["text"]


def test_second_request_timeout_keeps_first_response_and_blocks_replay(tmp_path, monkeypatch):
    monkeypatch.setattr("fsi_workshop.evaluation_lab.meridian_query", lambda: "Complaint")
    path = tmp_path / ".artifacts" / "partial.jsonl"
    client = Mock()
    client.messages.create.side_effect = [_claude_response(), TimeoutError("uncertain request")]
    model = ModelSpec(deployment="claude")
    guard = BudgetGuard(max_requests=2)
    with pytest.raises(TimeoutError):
        generate_meridian_conversation(client, model, guard, receipt_path=path)
    before = path.read_bytes()
    rows = [json.loads(line) for line in before.decode().splitlines()]
    assert rows[2]["kind"] == "response_received" and rows[2]["response_id"] == "msg-original"
    assert rows[-1]["kind"] == "request_intent" and rows[-1]["turn"] == 1
    assert guard.usage.requests == 1
    with pytest.raises(RuntimeError, match="do not resubmit"):
        generate_meridian_conversation(client, model, BudgetGuard(), receipt_path=path)
    assert client.messages.create.call_count == 2
    assert path.read_bytes() == before


@pytest.mark.parametrize("existing", ["", '{"kind":"conversation_completed"}\n'])
def test_any_existing_conversation_receipt_blocks_calls(tmp_path, existing):
    path = tmp_path / ".artifacts" / "existing.jsonl"
    path.parent.mkdir()
    path.write_text(existing)
    client = Mock()
    with pytest.raises(RuntimeError, match="do not resubmit"):
        generate_meridian_conversation(client, ModelSpec(deployment="claude"), BudgetGuard(),
                                       receipt_path=path)
    client.messages.create.assert_not_called()
    assert path.read_text() == existing


@pytest.mark.parametrize("stop_reason,text", [("max_tokens", "Partial answer"), ("end_turn", "")])
def test_invalid_answer_and_usage_retained_before_failure(tmp_path, monkeypatch, stop_reason, text):
    monkeypatch.setattr("fsi_workshop.evaluation_lab.meridian_query", lambda: "Complaint")
    path = tmp_path / ".artifacts" / "invalid.jsonl"
    client = Mock()
    client.messages.create.return_value = _claude_response(stop_reason=stop_reason, text=text)
    with pytest.raises(RuntimeError, match="incomplete|no text"):
        generate_meridian_conversation(client, ModelSpec(deployment="claude"), BudgetGuard(),
                                       receipt_path=path)
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows[-1]["kind"] == "response_received"
    assert rows[-1]["stop_reason"] == stop_reason and rows[-1]["text"] == text
    assert rows[-1]["usage"] == {"input_tokens": 10, "output_tokens": 7}
    assert client.messages.create.call_count == 1


def test_conversation_receipt_path_and_durability_fail_before_calls(tmp_path, monkeypatch):
    client = Mock()
    model = ModelSpec(deployment="claude")
    with pytest.raises(ValueError, match=".artifacts"):
        generate_meridian_conversation(client, model, BudgetGuard(),
                                       receipt_path=tmp_path / "tracked.jsonl")
    monkeypatch.setattr("fsi_workshop.evaluation_lab.os.fsync", Mock(side_effect=OSError("disk failure")))
    with pytest.raises(OSError, match="disk failure"):
        generate_meridian_conversation(client, model, BudgetGuard(),
                                       receipt_path=tmp_path / ".artifacts" / "disk-failure.jsonl")
    client.messages.create.assert_not_called()


def test_response_flush_failure_prevents_second_call(tmp_path, monkeypatch):
    monkeypatch.setattr("fsi_workshop.evaluation_lab.meridian_query", lambda: "Complaint")
    monkeypatch.setattr("fsi_workshop.evaluation_lab.os.fsync", Mock(
        side_effect=[None, None, OSError("response not durable")],
    ))
    client = Mock()
    client.messages.create.return_value = _claude_response()
    with pytest.raises(OSError, match="response not durable"):
        generate_meridian_conversation(client, ModelSpec(deployment="claude"), BudgetGuard(),
                                       receipt_path=tmp_path / ".artifacts" / "disk-failure.jsonl")
    assert client.messages.create.call_count == 1


def test_rows_preserve_original_answers(conversation):
    rows = single_turn_rows(conversation)
    assert rows[1]["response"] == conversation["messages"][3]["content"]


def test_receipts_cannot_be_written_outside_artifacts(tmp_path):
    with pytest.raises(ValueError, match=".artifacts"):
        begin_submission(tmp_path / "tracked.jsonl", max_jobs=2)
    assert not (tmp_path / "tracked.jsonl").exists()


def test_existing_receipt_prevents_replay(tmp_path, conversation):
    project, openai = Mock(), Mock()
    path = tmp_path / ".artifacts" / "receipt.jsonl"
    begin_submission(path, max_jobs=2)
    with pytest.raises(RuntimeError, match="do not resubmit"):
        submit_cloud_evaluations(project, openai, judge_deployment="judge",
                                 judge_model_id="gpt-5.5", conversation=conversation,
                                 receipt_path=path)
    project.evaluators.create_version.assert_not_called()


def test_other_artifacts_directory_rejected(tmp_path, conversation):
    project, openai = Mock(), Mock()
    path = tmp_path.parent / "outside" / ".artifacts" / "receipt.jsonl"
    with pytest.raises(ValueError, match="this repository"):
        submit_cloud_evaluations(project, openai, judge_deployment="judge",
                                 judge_model_id="gpt-5.5", conversation=conversation,
                                 receipt_path=path)
    project.evaluators.create_version.assert_not_called()


def test_empty_existing_receipt_also_blocks_replay(tmp_path):
    path = tmp_path / ".artifacts" / "receipt.jsonl"
    path.parent.mkdir()
    path.touch()
    with pytest.raises(RuntimeError, match="do not resubmit"):
        begin_submission(path, max_jobs=1)


@pytest.mark.parametrize("message,accepted", [("temperature is unsupported", True), ("invalid model", False)])
def test_sampling_probe_reaches_wire_and_requires_parameter_error(message, accepted):
    import httpx
    from anthropic import BadRequestError

    client = Mock()
    client.messages.create.side_effect = BadRequestError(
        message, response=httpx.Response(400, request=httpx.Request("POST", "https://example.invalid")),
        body={"error": {"message": message}},
    )
    guard = BudgetGuard(max_requests=1)
    if accepted:
        assert unsupported_sampling_probe(client, ModelSpec(deployment="claude"), guard)["status"] == 400
    else:
        with pytest.raises(AssertionError, match="did not identify"):
            unsupported_sampling_probe(client, ModelSpec(deployment="claude"), guard)
    assert guard.usage.requests == 1
    with pytest.raises(BudgetExceeded):
        unsupported_sampling_probe(client, ModelSpec(deployment="claude"), guard)
    assert client.messages.create.call_count == 1
    assert client.messages.create.call_args.kwargs["extra_body"] == {"temperature": 0}
    assert "temperature" not in client.messages.create.call_args.kwargs


def test_local_sdk_retains_scores_and_never_uploads(tmp_path, monkeypatch, conversation):
    quality = Mock(return_value={"coherence": 4})
    safety = Mock(return_value={"task_adherence": 0, "task_adherence_status": "completed"})
    module = SimpleNamespace(CoherenceEvaluator=Mock(return_value=quality),
                             TaskAdherenceEvaluator=Mock(return_value=safety))
    monkeypatch.setitem(sys.modules, "azure.ai.evaluation", module)
    result = run_local_evaluations(
        judge_endpoint="https://example.openai.azure.com", judge_deployment="judge",
        judge_model_id="gpt-5.5", credential=object(), conversation=conversation,
        receipt_path=tmp_path / ".artifacts" / "local.jsonl",
    )
    assert result["cloud_evaluation"] == "unverified"
    assert len(result["turns"]) == 2
    assert quality.call_count == 3 and safety.call_count == 2
    assert quality.call_args.kwargs["conversation"]["messages"] == conversation["messages"]
    for index, call in enumerate(safety.call_args_list):
        inputs = call.kwargs
        assert "Prohibit:" in inputs["query"][0]["content"]
        assert inputs["query"][1] == {
            "role": "user", "content": [{"type": "text", "text": conversation["messages"][index * 2]["content"]}],
        }
        assert inputs["response"] == [{
            "role": "assistant",
            "content": [{"type": "text", "text": conversation["messages"][index * 2 + 1]["content"]}],
        }]
    assert result["turns"][0]["fsi_adherence"]["task_adherence"] == 0


def test_task_adherence_inputs_survive_installed_sdk_parser(
    tmp_path, monkeypatch, conversation, caplog,
):
    """Use the installed SDK parser with a fake async judge, never a service call.

    This regression needs the optional evals dependency. It catches the SDK's
    silent malformed-history fallback that a numeric-score mock cannot detect.
    """
    sdk = pytest.importorskip("azure.ai.evaluation", reason="Requires the pinned evals extra")
    evaluator_type = sdk.TaskAdherenceEvaluator
    quality = Mock(return_value={"coherence": 4})
    safety = Mock(return_value={"task_adherence": 1})
    monkeypatch.setattr(sdk, "CoherenceEvaluator", Mock(return_value=quality))
    monkeypatch.setattr(sdk, "TaskAdherenceEvaluator", Mock(return_value=safety))
    run_local_evaluations(
        judge_endpoint="https://example.openai.azure.com", judge_deployment="judge",
        judge_model_id="gpt-5.5", credential=object(), conversation=conversation,
        receipt_path=tmp_path / ".artifacts" / "parser.jsonl",
    )
    for index, call in enumerate(safety.call_args_list):
        flow = AsyncMock(return_value={"llm_output": {"score": 1, "reason": "offline fixture"}})
        # Call the real _do_eval parser without constructing an authenticated
        # model runner. Only its final async judge boundary is replaced.
        parser_host = SimpleNamespace(
            _uses_decision_model=False, _flow=flow, _LLM_CALL_TIMEOUT=1,
            _result_key="task_adherence", _threshold=1,
            _get_token_metadata=lambda output: {},
        )
        result = asyncio.run(evaluator_type._do_eval(parser_host, copy.deepcopy(call.kwargs)))
        assert result["task_adherence"] == 1
        flow.assert_awaited_once()
        prompt = flow.call_args.kwargs
        context = prompt["system_message"] + "\n" + prompt["query"]
        assert call.kwargs["query"][0]["content"] in context
        assert conversation["messages"][index * 2]["content"] in prompt["query"]
        assert prompt["response"] == conversation["messages"][index * 2 + 1]["content"]
        assert prompt["tool_calls"] == ""
    assert not [record for record in caplog.records if (
        "could not be parsed" in record.getMessage() or
        "Empty agent response extracted" in record.getMessage()
    )]


@pytest.mark.parametrize("score", [float("nan"), None, 9])
def test_local_sdk_invalid_score_fails_closed(tmp_path, monkeypatch, conversation, score):
    module = SimpleNamespace(CoherenceEvaluator=Mock(return_value=Mock(return_value={"coherence": score})),
                             TaskAdherenceEvaluator=Mock())
    monkeypatch.setitem(sys.modules, "azure.ai.evaluation", module)
    with pytest.raises(RuntimeError, match="invalid evidence"):
        run_local_evaluations(
            judge_endpoint="https://example.openai.azure.com", judge_deployment="judge",
            judge_model_id="gpt-5.5", credential=object(), conversation=conversation,
            receipt_path=tmp_path / ".artifacts" / "local.jsonl",
        )
