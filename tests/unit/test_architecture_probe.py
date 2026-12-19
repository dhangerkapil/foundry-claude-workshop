"""Hosting claims require live deployment identity and consistent quota evidence."""

from __future__ import annotations

import copy
from pathlib import Path
from unittest.mock import Mock

import pytest

from fsi_workshop import architecture_probe as probe


def deployment(
    name: str = "workshop-small",
    model: str = "claude-haiku-5-5",
    version: str = "2",
    sku: str = "GlobalStandard",
) -> dict:
    return {
        "name": name,
        "properties": {"model": {"name": model, "version": version}},
        "sku": {"name": sku},
    }


def usage(
    model: str = "claude-haiku-5-5",
    used: float = 50,
    hosting: str = "azure",
    sku: str = "GlobalStandard",
) -> dict:
    suffix = ".Azure" if hosting == "azure" else ""
    return {
        "name": {"value": f"AIServices.{sku}.{model}{suffix}"},
        "currentValue": used,
        "limit": 100,
    }


def detect(
    monkeypatch: pytest.MonkeyPatch, deployments: list, usages: list, names: list[str] | None = None
) -> tuple[probe.ProbeResult, Mock]:
    cli = Mock(side_effect=[(True, deployments), (True, usages)])
    monkeypatch.setattr(probe, "_az", cli)
    result = probe.ProbeResult(configured_hosting="azure")
    probe.detect_hosting(
        result,
        "workshop-account",
        "eastus2",
        names or ["workshop-small"],
        resource_group="workshop-rg",
        subscription_id="subscription-placeholder",
    )
    return result, cli


def test_alias_uses_live_model_and_explicit_resource_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    result, cli = detect(monkeypatch, [deployment()], [usage()])
    assert result.hosting_match == "MATCH"
    assert result.deployments[0].deployment == "workshop-small"
    assert result.deployments[0].model == "claude-haiku-5-5"
    assert result.deployments[0].model_version == "2"
    assert "live model claude-haiku-5-5 version 2" in result.deployments[0].evidence
    assert cli.call_args_list[0].args == (
        "cognitiveservices",
        "account",
        "deployment",
        "list",
        "--name",
        "workshop-account",
        "--resource-group",
        "workshop-rg",
        "--subscription",
        "subscription-placeholder",
    )
    assert cli.call_args_list[1].args[-2:] == ("--subscription", "subscription-placeholder")


def test_alias_cannot_select_a_different_models_quota(monkeypatch: pytest.MonkeyPatch) -> None:
    actual = deployment(name="claude-sonnet-5-5")
    result, _ = detect(
        monkeypatch, [actual], [usage(model="claude-sonnet-5-5")], ["claude-sonnet-5-5"]
    )
    assert result.hosting_match == "unverified"
    assert result.deployments[0].detected == "unknown"


def test_quota_must_match_actual_deployment_sku(monkeypatch: pytest.MonkeyPatch) -> None:
    result, _ = detect(
        monkeypatch,
        [deployment(sku="DataZoneStandard")],
        [usage(hosting="anthropic"), usage(sku="DataZoneStandard")],
    )
    assert result.hosting_match == "MATCH"
    assert "DataZoneStandard" in result.deployments[0].evidence


@pytest.mark.parametrize(
    "problem",
    [
        "missing",
        "duplicate",
        "unreadable-model",
        "unknown-version",
        "both-pools",
        "no-pools",
        "contradiction",
        "duplicate-quota",
        "invalid-consumption",
    ],
)
def test_incomplete_or_conflicting_evidence_never_matches(
    monkeypatch: pytest.MonkeyPatch, problem: str
) -> None:
    deployments, usages = [deployment()], [usage()]
    if problem == "missing":
        deployments = []
    elif problem == "duplicate":
        deployments.append(copy.deepcopy(deployments[0]))
    elif problem == "unreadable-model":
        deployments[0]["properties"] = None
    elif problem == "unknown-version":
        deployments[0]["properties"]["model"]["version"] = "unknown"
    elif problem == "both-pools":
        usages.append(usage(hosting="anthropic"))
    elif problem == "no-pools":
        usages = []
    elif problem == "contradiction":
        deployments[0]["properties"]["model"]["version"] = "1"
    elif problem == "duplicate-quota":
        usages.append(copy.deepcopy(usages[0]))
    else:
        usages[0]["currentValue"] = float("nan")
    result, _ = detect(monkeypatch, deployments, usages)
    assert result.hosting_match == "unverified"
    assert result.detected_hosting == "unknown"


def test_one_unknown_does_not_hide_behind_another_deployments_match(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, _ = detect(monkeypatch, [deployment()], [usage()], ["workshop-small", "missing-alias"])
    assert result.deployments[0].detected == "azure"
    assert result.deployments[1].detected == "unknown"
    assert result.hosting_match == "unverified"
    assert result.detected_hosting == "unknown"


def test_mixed_deployment_hosting_is_not_a_match(monkeypatch: pytest.MonkeyPatch) -> None:
    deployments = [deployment(), deployment("workshop-sonnet", "claude-sonnet-5-5", "1")]
    usages = [usage(), usage("claude-sonnet-5-5", hosting="anthropic")]
    result, _ = detect(monkeypatch, deployments, usages, ["workshop-small", "workshop-sonnet"])
    assert result.detected_hosting == "mixed"
    assert result.hosting_match == "MISMATCH"


def test_missing_explicit_scope_does_not_use_cli_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    cli = Mock()
    monkeypatch.setattr(probe, "_az", cli)
    result = probe.ProbeResult(configured_hosting="azure")
    probe.detect_hosting(
        result,
        "workshop-account",
        "eastus2",
        ["workshop-small"],
        resource_group="",
        subscription_id="subscription-placeholder",
    )
    cli.assert_not_called()
    assert result.hosting_match == "unverified"


def test_unknown_hosting_does_not_publish_config_as_observed_capabilities(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config/compatibility.yaml").write_text(
        "capabilities:\n- capability: example\n  status: {hosted_on_azure: missing, hosted_on_anthropic: native}\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(probe, "_REPO_ROOT", tmp_path)
    result = probe.ProbeResult(configured_hosting="azure", detected_hosting="unknown")
    result.capabilities_lost = [{"capability": "stale-observation"}]
    probe.load_capabilities(result)
    assert result.capabilities_lost == []
    assert any("suppressed" in note for note in result.notes)
