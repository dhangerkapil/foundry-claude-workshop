"""Per-model thinking-off requests and caps follow the T9 probe matrix."""

import pytest

from fsi_workshop.config import ModelSpec
from fsi_workshop.thinking import (
    ADAPTIVE_HEADROOM_TOKENS,
    BETWEEN_TOOLS_HEADROOM_TOKENS,
    model_family,
    output_cap,
    thinking_off,
)


def spec(model_id: str, deployment: str = "dep") -> ModelSpec:
    return ModelSpec(deployment=deployment, model_id=model_id)


def test_haiku_turns_thinking_off_without_headroom():
    haiku = spec("claude-haiku-5-5", "fsiws-claude-haiku-5-5")
    assert model_family(haiku) == "haiku"
    assert thinking_off(haiku) == {"thinking": {"type": "disabled"}}
    assert output_cap(haiku, 400) == 400


def test_sonnet_needs_between_tools_and_keeps_headroom():
    sonnet = spec("claude-sonnet-5-5")
    assert thinking_off(sonnet) == {"thinking": {"type": "between_tools"}}
    assert output_cap(sonnet, 400) == 400 + BETWEEN_TOOLS_HEADROOM_TOKENS


@pytest.mark.parametrize("model_id", ["claude-opus-5-5", "gpt-5.5", ""])
def test_opus_and_unknown_models_send_nothing_and_reserve_adaptive_headroom(model_id):
    model = spec(model_id, deployment="custom-deployment")
    assert thinking_off(model) == {}
    assert output_cap(model, 300) == 300 + ADAPTIVE_HEADROOM_TOKENS


def test_family_falls_back_to_the_deployment_name():
    assert model_family(spec("", "claude-haiku-5-5")) == "haiku"


def test_returned_request_is_a_fresh_copy():
    haiku = spec("claude-haiku-5-5")
    thinking_off(haiku)["thinking"]["type"] = "adaptive"
    assert thinking_off(haiku) == {"thinking": {"type": "disabled"}}


@pytest.mark.parametrize("bad", [0, -1, True, 1.5])
def test_output_cap_rejects_invalid_answer_sizes(bad):
    with pytest.raises(ValueError):
        output_cap(spec("claude-haiku-5-5"), bad)


def test_duck_typed_spec_without_ids_is_treated_as_unknown():
    from types import SimpleNamespace

    spec = SimpleNamespace(output_cost_per_mtok=25.0)
    assert model_family(spec) is None  # type: ignore[arg-type]
    assert thinking_off(spec) == {}  # type: ignore[arg-type]
    assert output_cap(spec, 100) == 100 + ADAPTIVE_HEADROOM_TOKENS  # type: ignore[arg-type]
