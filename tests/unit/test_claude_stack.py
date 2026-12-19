"""Unit tests for the Claude 5.5 / anthropic 2.x / native Foundry mode stack (T6)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from fsi_workshop import auth, clients
from fsi_workshop.budget import estimate_usd, projected_class_load
from fsi_workshop.config import FoundrySpec, ModelSpec, get_config, load_models_config

EXAMPLE = Path("config") / "models.example.yaml"


@pytest.fixture
def example_config(monkeypatch):
    monkeypatch.setenv("FSI_WORKSHOP_MODELS_CONFIG", str(EXAMPLE.resolve()))
    for name in ("ANTHROPIC_FOUNDRY_AUTH_TOKEN", "ANTHROPIC_FOUNDRY_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    _no_tenant_check(monkeypatch)
    get_config.cache_clear()
    yield get_config()[1]
    get_config.cache_clear()


def _no_tenant_check(monkeypatch) -> None:
    """Keep agent_sdk_env tests independent of the developer's own az profile.

    get_config() loads .env (which may set AZURE_TENANT_ID), so point the CLI
    profile at a folder with no azureProfile.json: the default tenant is unknown.
    """
    monkeypatch.setenv("AZURE_CONFIG_DIR", str(Path(__file__).parent / "no-az-profile-here"))
    monkeypatch.delenv(auth.AGENT_SDK_AZURE_CONFIG_DIR_VAR, raising=False)


# ---- config ---------------------------------------------------------------


def test_example_roles_use_claude_5_5_with_default_quota() -> None:
    cfg = load_models_config(EXAMPLE)
    expected = {
        "opus": "claude-opus-5-5",
        "sonnet": "claude-sonnet-5-5",
        "small": "claude-haiku-5-5",
    }
    for role, model in expected.items():
        spec = cfg.role(role)
        assert spec.model_id == model
        assert (spec.rpm, spec.tpm, spec.otpm) == (40, 40000, 8000)
        assert spec.cache_min_tokens == 512
        assert "temperature" in spec.rejects_sampling
        assert spec.data_zone is False
    assert cfg.foundry.anthropic_version == ""


def test_example_prices_match_the_5_5_price_list() -> None:
    cfg = load_models_config(EXAMPLE)
    assert (cfg.role("opus").input_cost_per_mtok, cfg.role("opus").output_cost_per_mtok) == (4.0, 20.0)
    assert (cfg.role("sonnet").input_cost_per_mtok, cfg.role("sonnet").output_cost_per_mtok) == (2.0, 10.0)
    small = cfg.role("small")
    assert (small.input_cost_per_mtok, small.output_cost_per_mtok) == (0.10, 0.50)
    assert small.long_context_threshold_tokens == 100_000
    assert (small.long_context_input_cost_per_mtok, small.long_context_output_cost_per_mtok) == (0.50, 2.50)
    assert (small.long_context_cache_write_cost_per_mtok, small.long_context_cache_read_cost_per_mtok) == (0.625, 0.05)
    # Cache hits on Opus and Sonnet 5.5 are 0.05x base input, not the usual 0.1x.
    assert cfg.role("opus").cache_read_cost_per_mtok == 0.20
    assert cfg.role("sonnet").cache_read_cost_per_mtok == 0.10


def test_is_downgraded_is_gone_from_the_contract() -> None:
    assert "is_downgraded" not in ModelSpec.model_fields
    assert "downgrade_note" not in ModelSpec.model_fields
    assert "is_downgraded" not in EXAMPLE.read_text(encoding="utf-8")


def test_anthropic_version_accepts_only_known_versions() -> None:
    assert FoundrySpec(resource="r", anthropic_version="2023-06-01").anthropic_version == "2023-06-01"
    with pytest.raises(ValidationError):
        FoundrySpec(resource="r", anthropic_version="2024-01-01")


# ---- budget ---------------------------------------------------------------


def _haiku(**extra) -> ModelSpec:
    fields = {
        "deployment": "claude-haiku-5-5",
        "input_cost_per_mtok": 0.10,
        "output_cost_per_mtok": 0.50,
        "cache_write_cost_per_mtok": 0.125,
        "cache_read_cost_per_mtok": 0.01,
        "long_context_threshold_tokens": 100_000,
        "long_context_input_cost_per_mtok": 0.20,
        "long_context_output_cost_per_mtok": 1.0,
    }
    fields.update(extra)
    return ModelSpec(**fields)


def test_base_rates_apply_below_the_long_context_threshold() -> None:
    spec = _haiku(long_context_input_cost_per_mtok=0.20, long_context_output_cost_per_mtok=1.0)
    assert estimate_usd(spec, 1_000_000 // 20, 0) == pytest.approx(0.005)


def test_long_context_tier_reprices_the_whole_request() -> None:
    spec = _haiku(long_context_input_cost_per_mtok=0.20, long_context_output_cost_per_mtok=1.0)
    usd = estimate_usd(spec, 150_000, 1_000)
    assert usd == pytest.approx(150_000 / 1e6 * 0.20 + 1_000 / 1e6 * 1.0)


def test_long_context_counts_cached_prompt_tokens_and_scales_cache_rates() -> None:
    # No explicit long-context cache rates: they scale with the input ratio (2x).
    spec = _haiku()
    usd = estimate_usd(spec, 1_000, 0, cache_read_tokens=120_000)
    assert usd == pytest.approx(1_000 / 1e6 * 0.20 + 120_000 / 1e6 * 0.02)


def test_threshold_without_long_context_rates_is_rejected() -> None:
    # A budget check must never silently fall back to the cheaper base tier.
    with pytest.raises(ValidationError, match="long_context"):
        ModelSpec(deployment="h", input_cost_per_mtok=0.10, output_cost_per_mtok=0.50,
                  long_context_threshold_tokens=100_000)
    with pytest.raises(ValidationError, match="long_context"):
        _haiku(long_context_output_cost_per_mtok=0.0)


def test_example_haiku_long_context_estimate_and_budget_guard(example_config) -> None:
    from fsi_workshop.budget import BudgetExceeded, BudgetGuard

    small = example_config.role("small")
    usd = estimate_usd(small, 200_000, 1_000)
    assert usd == pytest.approx(200_000 / 1e6 * 0.50 + 1_000 / 1e6 * 2.50)  # $0.1025
    explicit = estimate_usd(small, 1_000, 0, cache_write_tokens=50_000, cache_read_tokens=60_000)
    assert explicit == pytest.approx(1_000 / 1e6 * 0.50 + 50_000 / 1e6 * 0.625 + 60_000 / 1e6 * 0.05)
    # The guard sees the long-context price: $0.1025 does not fit under $0.025.
    with pytest.raises(BudgetExceeded):
        BudgetGuard(max_usd=0.025).check_before_request(small, 200_000, 1_000)


def test_data_zone_adds_ten_percent() -> None:
    base = estimate_usd(_haiku(), 10_000, 1_000)
    assert estimate_usd(_haiku(data_zone=True), 10_000, 1_000) == pytest.approx(base * 1.10)


def test_class_load_reports_otpm() -> None:
    load = projected_class_load(_haiku(rpm=40, tpm=40_000, otpm=8_000), 10, 2_500, 0.8)
    assert load["deployment_otpm"] == 8_000


# ---- auth and clients -----------------------------------------------------


def test_default_scope_is_the_foundry_audience() -> None:
    assert auth.FOUNDRY_SCOPE == "https://ai.azure.com/.default"
    assert auth.token_provider.__defaults__ == (auth.FOUNDRY_SCOPE,)
    assert auth.acquire_token.__defaults__ == (auth.FOUNDRY_SCOPE,)


def test_clients_pin_anthropic_version_only_when_configured(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class FakeFoundry:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(clients, "AnthropicFoundry", FakeFoundry)
    monkeypatch.setattr(clients, "token_provider", lambda scope: (lambda: f"tok:{scope}"))
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_AUTH_TOKEN", raising=False)

    clients.build_client(FoundrySpec(resource="kd"))
    assert "default_headers" not in captured
    assert captured["base_url"] == "https://kd.services.ai.azure.com/anthropic/"
    assert "resource" not in captured
    assert captured["azure_ad_token_provider"]() == "tok:https://ai.azure.com/.default"

    captured.clear()
    clients.build_client(FoundrySpec(resource="kd", anthropic_version="2023-06-01"),
                         default_headers={"x-test": "1"})
    assert captured["default_headers"] == {"x-test": "1", "anthropic-version": "2023-06-01"}


# ---- Agent SDK native Foundry mode ---------------------------------------


def test_agent_sdk_env_is_native_foundry_mode(example_config) -> None:
    env = auth.agent_sdk_env()
    assert env["CLAUDE_CODE_USE_FOUNDRY"] == "1"
    assert env["ANTHROPIC_FOUNDRY_RESOURCE"] == example_config.foundry.resource
    assert "ANTHROPIC_FOUNDRY_BASE_URL" not in env
    assert env["ANTHROPIC_DEFAULT_OPUS_MODEL"] == example_config.role("opus").deployment
    assert env["ANTHROPIC_DEFAULT_SONNET_MODEL"] == example_config.role("sonnet").deployment
    assert env["ANTHROPIC_DEFAULT_HAIKU_MODEL"] == example_config.role("small").deployment
    for stale in ("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_SMALL_FAST_MODEL"):
        assert stale not in env


def test_agent_sdk_env_never_mints_a_token(example_config, monkeypatch) -> None:
    def boom(*_args, **_kwargs):
        raise AssertionError("agent_sdk_env must not acquire a token")

    monkeypatch.setattr(auth, "acquire_token", boom)
    monkeypatch.setattr(auth, "get_credential", boom)
    auth.agent_sdk_env()


def test_agent_sdk_env_set_process_removes_static_token_vars(example_config, monkeypatch) -> None:
    for name in auth.AGENT_SDK_FORBIDDEN_VARS:
        monkeypatch.setenv(name, "stale")
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_BASE_URL", "https://elsewhere.example/anthropic")
    for name in ("CLAUDE_CODE_USE_FOUNDRY", "ANTHROPIC_FOUNDRY_RESOURCE",
                 "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
                 "ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_MODEL",
                 "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"):
        monkeypatch.setenv(name, "placeholder")

    import os

    auth.agent_sdk_env(set_process=True)
    for name in auth.AGENT_SDK_FORBIDDEN_VARS:
        assert name not in os.environ
    assert "ANTHROPIC_FOUNDRY_BASE_URL" not in os.environ
    assert os.environ["CLAUDE_CODE_USE_FOUNDRY"] == "1"
    assert os.environ["ANTHROPIC_FOUNDRY_RESOURCE"] == example_config.foundry.resource


def test_agent_sdk_env_uses_base_url_when_no_resource(monkeypatch, tmp_path) -> None:
    _no_tenant_check(monkeypatch)
    text = EXAMPLE.read_text(encoding="utf-8").replace(
        "  resource: your-foundry-resource\n", "  resource: \"\"\n"
    )
    path = tmp_path / "models.yaml"
    path.write_text(text, encoding="utf-8")
    monkeypatch.setenv("FSI_WORKSHOP_MODELS_CONFIG", str(path))
    get_config.cache_clear()
    try:
        env = auth.agent_sdk_env()
    finally:
        get_config.cache_clear()
    assert "ANTHROPIC_FOUNDRY_RESOURCE" not in env
    assert env["ANTHROPIC_FOUNDRY_BASE_URL"].endswith("/anthropic")


def test_agent_sdk_env_removes_inherited_foundry_auth_token(example_config, monkeypatch) -> None:
    import os

    assert "ANTHROPIC_FOUNDRY_AUTH_TOKEN" in auth.AGENT_SDK_FORBIDDEN_VARS
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_AUTH_TOKEN", "inherited-static-token")
    env = auth.agent_sdk_env(set_process=True)
    assert "ANTHROPIC_FOUNDRY_AUTH_TOKEN" not in os.environ
    assert "ANTHROPIC_FOUNDRY_AUTH_TOKEN" not in env


def test_base_url_mode_clears_inherited_resource(monkeypatch, tmp_path) -> None:
    import os

    _no_tenant_check(monkeypatch)
    text = EXAMPLE.read_text(encoding="utf-8").replace(
        "  resource: your-foundry-resource\n", "  resource: \"\"\n"
    )
    path = tmp_path / "models.yaml"
    path.write_text(text, encoding="utf-8")
    monkeypatch.setenv("FSI_WORKSHOP_MODELS_CONFIG", str(path))
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_RESOURCE", "inherited-resource")
    get_config.cache_clear()
    try:
        auth.agent_sdk_env(set_process=True)
    finally:
        get_config.cache_clear()
    assert os.environ["ANTHROPIC_FOUNDRY_BASE_URL"].endswith("/anthropic")
    assert "ANTHROPIC_FOUNDRY_RESOURCE" not in os.environ


def _profile(folder: Path, tenant: str) -> Path:
    import json

    folder.mkdir(parents=True, exist_ok=True)
    body = {"subscriptions": [{"id": "s1", "tenantId": "other", "isDefault": False},
                              {"id": "s2", "tenantId": tenant, "isDefault": True}]}
    # az writes this file with a UTF-8 BOM.
    (folder / "azureProfile.json").write_text(json.dumps(body), encoding="utf-8-sig")
    return folder


def test_cli_default_tenant_reads_the_profile(tmp_path) -> None:
    assert auth.cli_default_tenant(str(_profile(tmp_path / "p", "t-1"))) == "t-1"
    assert auth.cli_default_tenant(str(tmp_path / "missing")) is None


def test_agent_sdk_env_refuses_a_cli_default_in_another_tenant(example_config, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("AZURE_CONFIG_DIR", str(_profile(tmp_path / "cli", "home-tenant")))
    monkeypatch.setenv("AZURE_TENANT_ID", "resource-tenant")
    for name in ("AZURE_CLIENT_SECRET", "AZURE_CLIENT_CERTIFICATE_PATH", "AZURE_FEDERATED_TOKEN_FILE"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(RuntimeError, match="az login --tenant"):
        auth.agent_sdk_env()
    # Opting out is explicit.
    auth.agent_sdk_env(check_tenant=False)


def test_agent_sdk_env_forwards_a_dedicated_cli_profile(example_config, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("AZURE_CONFIG_DIR", str(_profile(tmp_path / "cli", "home-tenant")))
    dedicated = _profile(tmp_path / "sdk", "resource-tenant")
    monkeypatch.setenv("AZURE_TENANT_ID", "Resource-Tenant")
    monkeypatch.setenv(auth.AGENT_SDK_AZURE_CONFIG_DIR_VAR, str(dedicated))
    env = auth.agent_sdk_env()
    assert env["AZURE_CONFIG_DIR"] == str(dedicated)


def test_agent_sdk_env_skips_tenant_check_for_service_principals(example_config, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("AZURE_CONFIG_DIR", str(_profile(tmp_path / "cli", "home-tenant")))
    monkeypatch.setenv("AZURE_TENANT_ID", "resource-tenant")
    monkeypatch.setenv("AZURE_FEDERATED_TOKEN_FILE", str(tmp_path / "token"))
    auth.agent_sdk_env()


def test_resource_config_ignores_ambient_locators(monkeypatch) -> None:
    # Real SDK constructor: an exported base URL or resource must not conflict
    # with, or redirect, a resource-only workshop config.
    monkeypatch.setattr(clients, "token_provider", lambda scope: (lambda: "tok"))
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_BASE_URL", "https://elsewhere.example/anthropic")
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_RESOURCE", "elsewhere")
    client = clients.build_client(FoundrySpec(resource="kd"))
    assert str(client.base_url) == "https://kd.services.ai.azure.com/anthropic/"
