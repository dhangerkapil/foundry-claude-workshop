"""Preflight checks added in T6: hosting type, Haiku, inference roles, regulated profile."""

from __future__ import annotations

from pathlib import Path

from fsi_workshop import cli
from fsi_workshop.config import load_models_config

EXAMPLE = Path("config") / "models.example.yaml"


def _dep(name: str, model: str, version: str) -> dict:
    return {
        "name": name,
        "properties": {
            "provisioningState": "Succeeded",
            "model": {"format": "Anthropic", "name": model, "version": version},
            "rateLimits": [{"key": "request", "count": 40}, {"key": "token", "count": 40000}],
        },
    }


def _rows(report: cli.Report) -> dict[str, cli.Status]:
    return {row.name: row.status for row in report.checks}


def _deployments(small_model: str = "claude-haiku-5-5", version: str = "2") -> list[dict]:
    return [
        _dep("claude-opus-5-5", "claude-opus-5-5", version),
        _dep("claude-sonnet-5-5", "claude-sonnet-5-5", version),
        _dep("claude-haiku-5-5", small_model, version),
    ]


def test_owner_and_contributor_are_not_inference_roles() -> None:
    assert "Owner" not in cli.INFERENCE_ROLES
    assert "Contributor" not in cli.INFERENCE_ROLES
    assert "Azure AI User" in cli.INFERENCE_ROLES


def test_hosting_type_comes_from_model_version() -> None:
    cfg = load_models_config(EXAMPLE)
    report = cli.Report()
    cli.check_model_deployments(report, cfg, _deployments(version="2"))
    rows = _rows(report)
    assert rows["Role 'opus' hosting"] is cli.Status.PASS
    assert rows["Haiku for the small role"] is cli.Status.PASS

    report = cli.Report()
    cli.check_model_deployments(report, cfg, _deployments(version="1"))
    assert _rows(report)["Role 'sonnet' hosting"] is cli.Status.FAIL


def test_small_role_on_sonnet_warns() -> None:
    cfg = load_models_config(EXAMPLE)
    report = cli.Report()
    cli.check_model_deployments(report, cfg, _deployments(small_model="claude-sonnet-5-5"))
    assert _rows(report)["Haiku for the small role"] is cli.Status.WARN


def _resource_report(monkeypatch, disable_local_auth: bool, profile: str) -> dict:
    def fake_az(*args, **_kwargs):
        if args[:3] == ("cognitiveservices", "account", "show"):
            return True, {"location": "eastus2", "kind": "AIServices",
                          "properties": {"disableLocalAuth": disable_local_auth}}
        return True, []

    monkeypatch.setattr(cli, "_az", fake_az)
    cfg = load_models_config(EXAMPLE)
    settings = cli.Settings(resource_group="rg")
    report = cli.Report()
    cli.check_foundry_resource(report, settings, cfg, profile)
    return _rows(report)


def test_regulated_profile_fails_when_local_auth_is_enabled(monkeypatch) -> None:
    assert _resource_report(monkeypatch, False, "regulated")["API key authentication"] is cli.Status.FAIL
    assert _resource_report(monkeypatch, False, "standard")["API key authentication"] is cli.Status.WARN
    assert _resource_report(monkeypatch, True, "regulated")["API key authentication"] is cli.Status.PASS


def test_preflight_parser_accepts_profile() -> None:
    args = cli.build_parser().parse_args(["preflight", "--offline", "--profile", "regulated"])
    assert args.profile == "regulated"
