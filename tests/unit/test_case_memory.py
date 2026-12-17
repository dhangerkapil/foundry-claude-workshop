"""Safety/recovery tests for notebook 51, without calling Azure."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from fsi_workshop import clients, config
from fsi_workshop.budget import BudgetGuard
from fsi_workshop.case_memory import (
    MEMORY_TTL_SECONDS,
    DurableCase,
    RecoveryRequired,
    case_evidence,
    ensure_memory_store,
    memory_definition,
    recalled_context,
    remember_preference,
    review_case,
)


@pytest.fixture
def alert():
    return {"synthetic": True, "alert_id": "AML-1", "case": {"case_id": "CASE-1"},
            "summary": "Synthetic transactions need human review", "transaction_ids": ["TXN-1"],
            "customer_id": "MFG-C-1", "expected": {"disposition": "answer key"}, "eval_split": "dev"}


def test_evidence_does_not_leak_answer_key(alert):
    evidence = case_evidence(alert)
    assert "expected" not in evidence and "eval_split" not in evidence
    assert evidence["case_id"] == "CASE-1"


@pytest.mark.parametrize("change", [{"synthetic": False}, {"case": {"case_id": "../escape"}},
                                    {"summary": ""}])
def test_untrusted_case_rejected(alert, change):
    with pytest.raises(ValueError):
        case_evidence(alert | change)


def test_completed_stage_survives_new_instance_and_does_not_replay(tmp_path, alert):
    evidence = case_evidence(alert)
    first = DurableCase(tmp_path, evidence)
    result = first.run_once("draft", {"input": "one"}, lambda: {"text": "saved"})
    reopened = DurableCase(tmp_path, evidence)

    def forbidden():
        raise AssertionError("This action must not run twice")

    assert reopened.run_once("draft", {"input": "one"}, forbidden) == result
    assert reopened.completed("draft") == {"text": "saved"}


@pytest.mark.parametrize(("reason", "text"), [
    ("max_tokens", "Partial"), ("end_turn", " "), ("end_turn", "Draft"),
])
def test_case_draft_charged_once_and_only_complete_text_reused(tmp_path, alert, monkeypatch, reason, text):
    spec = config.ModelSpec(deployment="small", model_id="claude-haiku-5-5", otpm=8_000)
    monkeypatch.setattr(config, "get_config", lambda: (None, SimpleNamespace(role=lambda _: spec)))
    client = MagicMock()
    monkeypatch.setattr(clients, "build_client", lambda *, max_retries: client)
    create = client.__enter__.return_value.messages.create
    create.return_value = SimpleNamespace(stop_reason=reason, usage={"output_tokens": 37},
                                          content=[SimpleNamespace(type="text", text=text)])
    case = DurableCase(tmp_path, case_evidence(alert))
    memory = {"search": {"memories": [{"memory_item": {"content": "Use headings"}}]}}
    guard = BudgetGuard(max_requests=1)
    if reason == "end_turn" and text.strip():
        draft = review_case(case, memory, guard=guard)
        assert draft["stop_reason"] == reason and draft["draft"] == text
        assert review_case(case, memory, guard=guard) == draft
    else:
        with pytest.raises(ValueError, match="Incomplete case draft"):
            review_case(case, memory, guard=guard)
        assert case.completed("claude_review") is None
        with pytest.raises(RecoveryRequired):
            review_case(case, memory, guard=guard)
    assert guard.usage.output_tokens == 37 and guard.usage.requests == 1
    create.assert_called_once()
    assert create.call_args.kwargs["max_tokens"] == 2_048
    assert create.call_args.kwargs["thinking"] == {"type": "disabled"}


def test_old_checkpoint_cannot_establish_completion(tmp_path, alert, monkeypatch):
    spec = config.ModelSpec(deployment="small")
    monkeypatch.setattr(config, "get_config", lambda: (None, SimpleNamespace(role=lambda _: spec)))
    case = DurableCase(tmp_path, case_evidence(alert))
    inputs = {"evidence": case.evidence, "untrusted_formatting_memory": ["Headings"], "model": "small"}
    case.run_once("claude_review", inputs, lambda: {"draft": "Partial", "status": "pending_human_review"})
    memory = {"search": {"memories": [{"memory_item": {"content": "Headings"}}]}}
    with pytest.raises(RecoveryRequired, match="completion evidence"):
        review_case(case, memory, guard=BudgetGuard(max_requests=0))


def test_interrupted_effect_is_never_replayed(tmp_path, alert):
    evidence = case_evidence(alert)
    case = DurableCase(tmp_path, evidence)
    attempts = []

    def crash():
        attempts.append("remote side effect may have happened")
        raise RuntimeError("connection lost after submission")

    with pytest.raises(RuntimeError, match="connection lost"):
        case.run_once("external", {}, crash)
    with pytest.raises(RecoveryRequired, match="uncertain"):
        DurableCase(tmp_path, evidence).run_once("external", {}, crash)
    assert len(attempts) == 1


def test_changed_source_or_stage_input_cannot_reuse_checkpoint(tmp_path, alert):
    evidence = case_evidence(alert)
    case = DurableCase(tmp_path, evidence)
    case.run_once("draft", {"input": 1}, lambda: {"answer": 2})
    with pytest.raises(ValueError, match="changed inputs"):
        case.run_once("draft", {"input": 2}, lambda: {"answer": 3})
    with pytest.raises(ValueError, match="evidence changed"):
        DurableCase(tmp_path, evidence | {"summary": "different case evidence"})


def test_corrupt_checkpoint_detected(tmp_path, alert):
    case = DurableCase(tmp_path, case_evidence(alert))
    case.run_once("draft", {}, lambda: {"answer": "original"})
    case.path.write_text(case.path.read_text().replace("original", "altered"))
    with pytest.raises(ValueError, match="integrity"):
        case.snapshot()


def test_memory_definition_ttl_and_no_case_summary_extraction():
    definition = memory_definition("gpt-control", "embedding-control")
    assert definition.options.default_ttl_seconds.total_seconds() == MEMORY_TTL_SECONDS
    assert definition.options.chat_summary_enabled is False
    assert definition.options.procedural_memory_enabled is False


def test_existing_store_must_match_and_is_never_updated():
    expected = memory_definition("gpt-control", "embedding-control")
    operations = SimpleNamespace(get=lambda **kwargs: SimpleNamespace(definition=expected))
    project = SimpleNamespace(beta=SimpleNamespace(memory_stores=operations))
    assert ensure_memory_store(project, name="fsiws-memory-51", chat_model="gpt-control",
                               embedding_model="embedding-control").definition is expected
    with pytest.raises(ValueError, match="differs"):
        ensure_memory_store(project, name="fsiws-memory-51", chat_model="other-control",
                            embedding_model="embedding-control")


class FakeMemoryOperations:
    def __init__(self):
        self.updates = []
        self.searches = []

    def begin_update_memories(self, **kwargs):
        self.updates.append(kwargs)
        return SimpleNamespace(update_id="update-one", done=lambda: True,
                               result=lambda **kw: {"memory_operations": [{"kind": "create"}],
                                                   "usage": {"input_tokens": 12}})

    def search_memories(self, **kwargs):
        self.searches.append(kwargs)
        return {"search_id": "search-one", "memories": [{"memory_item": {"content": "Three sections"}}],
                "usage": {"input_tokens": 5}}


def test_memory_calls_are_scoped_and_completed_stages_do_not_replay(tmp_path, alert):
    operations = FakeMemoryOperations()
    project = SimpleNamespace(beta=SimpleNamespace(memory_stores=operations))
    evidence = case_evidence(alert)
    first = remember_preference(project, DurableCase(tmp_path, evidence), store_name="fsiws-memory-51")
    second = remember_preference(project, DurableCase(tmp_path, evidence), store_name="fsiws-memory-51")
    assert first == second
    assert len(operations.updates) == len(operations.searches) == 1
    assert operations.updates[0]["scope"] == operations.searches[0]["scope"]
    assert operations.updates[0]["scope"].startswith("fsiws-nb51-CASE-1-")
    assert DurableCase(tmp_path, evidence).snapshot()["stages"]["memory_update"]["service_operation_id"] == "update-one"
    assert "Synthetic transactions" not in operations.updates[0]["items"]
    assert recalled_context(first) == ["Three sections"]


def test_empty_recall_fails_and_never_resubmits_memory(tmp_path, alert):
    operations = FakeMemoryOperations()
    operations.search_memories = lambda **kwargs: {"memories": []}
    project = SimpleNamespace(beta=SimpleNamespace(memory_stores=operations))
    case = DurableCase(tmp_path, case_evidence(alert))
    with pytest.raises(ValueError, match="no preference"):
        remember_preference(project, case, store_name="fsiws-memory-51")
    with pytest.raises(RecoveryRequired):
        remember_preference(project, case, store_name="fsiws-memory-51")
    assert len(operations.updates) == 1


def test_uncertain_memory_update_retains_operation_id_and_is_not_resubmitted(tmp_path, alert):
    operations = FakeMemoryOperations()

    def interrupted(**kwargs):
        operations.updates.append(kwargs)
        return SimpleNamespace(update_id="submitted-update", done=lambda: False,
                               result=lambda **kw: None)

    operations.begin_update_memories = interrupted
    project = SimpleNamespace(beta=SimpleNamespace(memory_stores=operations))
    evidence = case_evidence(alert)
    case = DurableCase(tmp_path, evidence)
    with pytest.raises(RecoveryRequired, match="still running"):
        remember_preference(project, case, store_name="fsiws-memory-51")
    reopened = DurableCase(tmp_path, evidence)
    row = reopened.snapshot()["stages"]["memory_update"]
    assert row["status"] == "started"
    assert row["service_operation_id"] == "submitted-update"
    with pytest.raises(RecoveryRequired, match="uncertain"):
        remember_preference(project, reopened, store_name="fsiws-memory-51")
    assert len(operations.updates) == 1
    assert operations.searches == []


@pytest.mark.parametrize("content", ["", "x" * 2001, None])
def test_malformed_or_oversized_recall_rejected(content):
    with pytest.raises(ValueError):
        recalled_context({"search": {"memories": [{"memory_item": {"content": content}}]}})
