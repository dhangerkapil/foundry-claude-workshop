"""The T9 probe helpers send small output and tool-call ceilings on every agent call."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "probes"))

import _common  # noqa: E402
import p10_hosted_rai_config  # noqa: E402


class _Event:
    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    def model_dump(self, **_: Any) -> dict[str, Any]:
        return self._data


class _FakeProject:
    """Stands in for AIProjectClient: records every Responses request, no network."""

    def __init__(self, result: Any) -> None:
        self.result = result
        self.requests: list[dict[str, Any]] = []
        self.responses = self

    def get_openai_client(self, *, agent_name: str) -> _FakeProject:
        return self

    def with_options(self, **_: Any) -> _FakeProject:
        return self

    def __enter__(self) -> _FakeProject:
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def create(self, **request: Any) -> Any:
        self.requests.append(request)
        return self.result


@pytest.mark.parametrize("kwargs", [
    {"max_output_tokens": 0},
    {"max_output_tokens": 4096},
    {"max_tool_calls": 0},
    {"max_tool_calls": 50},
])
def test_agent_request_refuses_missing_or_large_ceilings(kwargs: dict[str, int]) -> None:
    with pytest.raises(ValueError):
        _common.agent_request("Reply OK.", **kwargs)


@pytest.mark.parametrize(("final", "limit_reached"), [
    ({"type": "response.incomplete",
      "response": {"status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"}}},
     "max_output_tokens"),
    ({"type": "response.completed", "response": {"status": "completed"}}, None),
])
def test_invoke_agent_sends_ceilings_and_reports_a_limit_stop(
        final: dict[str, Any], limit_reached: str | None) -> None:
    project = _FakeProject(iter([
        _Event({"type": "response.created",
                "response": {"max_output_tokens": 16, "max_tool_calls": 1}}),
        _Event(final),
    ]))

    outcome = _common.invoke_agent(project, "fsiws-example", "Reply OK.",
                                   max_output_tokens=16, max_tool_calls=1)

    assert project.requests == [{"input": "Reply OK.", "stream": True,
                                 "max_output_tokens": 16, "max_tool_calls": 1}]
    assert outcome["limits"] == {"max_output_tokens": 16, "max_tool_calls": 1}
    assert outcome["echoed_limits"] == {"max_output_tokens": 16, "max_tool_calls": 1}
    assert outcome["limit_reached"] == limit_reached


def test_invoke_agent_applies_the_default_ceilings() -> None:
    project = _FakeProject(iter([_Event({"type": "response.completed",
                                         "response": {"status": "completed"}})]))

    _common.invoke_agent(project, "fsiws-example", "Reply OK.")

    assert project.requests[0]["max_output_tokens"] <= 1024
    assert project.requests[0]["max_tool_calls"] <= 8


def test_hosted_invoke_sends_and_records_the_output_ceiling() -> None:
    project = _FakeProject(SimpleNamespace(status="completed", output_text="OK", usage=None,
                                           max_output_tokens=None, incomplete_details=None))

    outcome = p10_hosted_rai_config.invoke(project, "fsiws-example", "Reply OK.",
                                           max_output_tokens=16)

    assert project.requests == [{"input": "Reply OK.", "max_output_tokens": 16}]
    assert outcome["limits"] == {"max_output_tokens": 16}
    assert outcome["echoed_max_output_tokens"] is None
