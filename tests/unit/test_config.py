from pathlib import Path

import pytest

from fsi_workshop.config import (
    ModelsConfig,
    ModelSpec,
    Settings,
    get_config,
    leaked_credential_vars,
    load_models_config,
)


def test_load_models_config_accepts_example_contract() -> None:
    cfg = load_models_config(Path("config") / "models.example.yaml")

    assert isinstance(cfg, ModelsConfig)
    assert cfg.role("sonnet").deployment == "claude-sonnet-5-5"
    assert cfg.role("sonnet").cache_write_cost_per_mtok == pytest.approx(2.50)
    assert cfg.role("sonnet").cache_read_cost_per_mtok == pytest.approx(0.10)
    assert cfg.capacity.max_pool_utilisation == pytest.approx(0.75)


def test_model_spec_records_prompt_cache_rates() -> None:
    spec = ModelSpec(
        deployment="claude-sonnet-5-5",
        cache_write_cost_per_mtok=2.5,
        cache_read_cost_per_mtok=0.2,
    )

    assert spec.cache_write_cost_per_mtok == pytest.approx(2.5)
    assert spec.cache_read_cost_per_mtok == pytest.approx(0.2)


def test_get_config_returns_settings_and_models_tuple(tmp_path, monkeypatch) -> None:
    models_path = tmp_path / "models.yaml"
    example_config = (Path("config") / "models.example.yaml").read_text(encoding="utf-8")
    models_path.write_text(example_config, encoding="utf-8")
    monkeypatch.setenv("FSI_WORKSHOP_MODELS_CONFIG", str(models_path))
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_API_KEY", raising=False)
    get_config.cache_clear()

    settings, cfg = get_config()

    assert isinstance(settings, Settings)
    assert isinstance(cfg, ModelsConfig)
    assert cfg.role("small").model_id == "claude-haiku-5-5"
    get_config.cache_clear()


def test_leaked_credential_vars_reports_forbidden_values(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_AUTH_TOKEN", "token")
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_API_KEY", "")

    assert leaked_credential_vars() == ["ANTHROPIC_FOUNDRY_AUTH_TOKEN"]
