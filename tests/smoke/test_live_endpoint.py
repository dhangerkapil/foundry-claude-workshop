import os

import pytest

from fsi_workshop.clients import workshop_client

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        os.getenv("FSI_WORKSHOP_LIVE") != "1",
        reason="set FSI_WORKSHOP_LIVE=1 to run live Foundry smoke tests",
    ),
]


def test_minimal_messages_call_returns_usage() -> None:
    client, model, _cfg = workshop_client("sonnet")

    message = client.messages.create(
        model=model.deployment,
        max_tokens=8,
        messages=[{"role": "user", "content": "Reply with OK."}],
    )

    assert message.usage.input_tokens > 0
    assert message.usage.output_tokens >= 0


def test_count_tokens_returns_positive_input_tokens() -> None:
    client, model, _cfg = workshop_client("sonnet")

    counted = client.messages.count_tokens(
        model=model.deployment,
        messages=[{"role": "user", "content": "Count this tiny prompt."}],
    )

    assert counted.input_tokens > 0


def test_temperature_is_rejected_by_sdk_signature() -> None:
    client, model, _cfg = workshop_client("sonnet")

    with pytest.raises(TypeError):
        client.messages.create(
            model=model.deployment,
            max_tokens=8,
            temperature=0,
            messages=[{"role": "user", "content": "This request should not be sent."}],
        )


def test_low_max_tokens_reports_max_tokens_stop_reason() -> None:
    client, model, _cfg = workshop_client("sonnet")

    message = client.messages.create(
        model=model.deployment,
        max_tokens=1,
        messages=[{"role": "user", "content": "Reply with one short sentence about banking."}],
    )

    # Text content may be empty because adaptive thinking can consume the tiny output budget.
    assert message.stop_reason == "max_tokens"
    assert message.usage.input_tokens > 0


def test_small_role_is_haiku_on_the_2026_10_21_api_version() -> None:
    client, model, cfg = workshop_client("small")

    raw = client.messages.with_raw_response.create(
        model=model.deployment,
        max_tokens=16,
        messages=[{"role": "user", "content": "Reply with OK."}],
    )
    message = raw.parse()

    assert "haiku" in message.model
    expected = cfg.foundry.anthropic_version or "2026-10-21"
    assert raw.http_request.headers["anthropic-version"] == expected
    assert message.usage.output_tokens > 0
