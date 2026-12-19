"""T101 / Kapil's decision C3: retries off and an Agent SDK output cap, in code."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from fsi_workshop import clients
from fsi_workshop.agent_sdk_demos import AGENT_SDK_MAX_OUTPUT_TOKENS, _capped_env


def test_default_retries_unchanged_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(clients.MAX_RETRIES_ENV, raising=False)
    assert clients.default_max_retries() == clients.DEFAULT_MAX_RETRIES == 5


def test_retries_env_turns_retries_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(clients.MAX_RETRIES_ENV, "0")
    assert clients.default_max_retries() == 0


@pytest.mark.parametrize("value", ["-1", "two", "1.5"])
def test_retries_env_rejects_invalid(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv(clients.MAX_RETRIES_ENV, value)
    with pytest.raises(ValueError):
        clients.default_max_retries()


@pytest.mark.parametrize("builder", ["build_client", "build_async_client"])
def test_builders_apply_env_retries(monkeypatch: pytest.MonkeyPatch, builder: str) -> None:
    seen: dict[str, object] = {}

    def fake(**kwargs: object) -> dict[str, object]:
        seen.update(kwargs)
        return kwargs

    monkeypatch.setenv(clients.MAX_RETRIES_ENV, "0")
    monkeypatch.delenv("FSI_WORKSHOP_VALIDATION_BUDGET", raising=False)
    monkeypatch.setattr(clients, "assert_no_key_credentials", lambda: None)
    monkeypatch.setattr(clients, "token_provider", lambda scope: (lambda: "t"))
    monkeypatch.setattr(clients, "AnthropicFoundry", fake)
    monkeypatch.setattr(clients, "AsyncAnthropicFoundry", fake)
    # Gitignored config/models.yaml is absent in CI: use a minimal Foundry spec.
    foundry = SimpleNamespace(anthropic_base_url="https://example.invalid/anthropic", anthropic_version="")
    getattr(clients, builder)(foundry)
    assert seen["max_retries"] == 0
    getattr(clients, builder)(foundry, max_retries=3)
    assert seen["max_retries"] == 3


def test_agent_sdk_env_gets_output_cap() -> None:
    assert _capped_env({})["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == str(AGENT_SDK_MAX_OUTPUT_TOKENS)
    assert _capped_env({"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "999999"})["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == str(
        AGENT_SDK_MAX_OUTPUT_TOKENS
    )
    assert _capped_env({"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "512"})["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == "512"
    assert _capped_env({"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "junk"})["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == str(
        AGENT_SDK_MAX_OUTPUT_TOKENS
    )


def test_af_chat_client_reuses_shared_async_client(monkeypatch: pytest.MonkeyPatch) -> None:
    import agent_framework.foundry as af_foundry

    from fsi_workshop import af_claude

    built: dict[str, object] = {}
    native = object()

    def fake_build(foundry: object, *, scope: str) -> object:
        built["scope"] = scope
        return native

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            built.update(kwargs)

    spec = SimpleNamespace(deployment="fsiws-claude-haiku-5-5")
    cfg = SimpleNamespace(foundry=object(), role=lambda role: spec)
    monkeypatch.setattr(af_claude, "get_config", lambda: (None, cfg))
    monkeypatch.setattr(af_claude, "assert_no_key_credentials", lambda: None)
    monkeypatch.setattr(af_claude, "build_async_client", fake_build)
    monkeypatch.setattr(af_foundry, "AnthropicFoundryClient", FakeClient)
    _client, returned = af_claude.foundry_chat_client("small")
    assert returned is spec
    assert built["anthropic_client"] is native
    assert built["model"] == "fsiws-claude-haiku-5-5"
    assert "base_url" not in built
