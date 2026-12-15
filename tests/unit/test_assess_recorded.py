"""Minimized, genuinely recorded ARM response shapes from 2026-12-15.

Provenance: the repository's private ``.artifacts/t16/azure_probe.py`` writes
``response.text`` from account GET and deployments GET, API 2025-06-01.
``account.json`` was saved at 04:28:02 UTC and ``deployments.json`` at
04:28:05 UTC. These are earlier project recordings, NOT a T14 live assessment.

Projection removes IDs, resource/deployment names, endpoints, tags, identities,
system metadata and unrelated properties. The deployment projection retains
every Anthropic item and omits the other publishers. Public model names,
versions, SKU names, provisioning state and posture booleans are unchanged.
The ``value`` collection envelope is from the original response, not invented.
No recordings of regional models, usages, role assignments, agent versions or
index schemas are asserted here; those require separately verified provenance.
"""

from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlsplit

import pytest

from fsi_workshop import assess

ACCOUNT_RESPONSE = {
    "location": "eastus2",
    "properties": {
        "provisioningState": "Succeeded",
        "disableLocalAuth": True,
        "publicNetworkAccess": "Enabled",
    },
}

DEPLOYMENTS_RESPONSE = {
    "value": [
        {
            "properties": {
                "provisioningState": "Succeeded",
                "model": {"format": "Anthropic", "name": "claude-opus-5", "version": "2"},
            },
            "sku": {"name": "GlobalStandard"},
        },
        {
            "properties": {
                "provisioningState": "Succeeded",
                "model": {"format": "Anthropic", "name": "claude-sonnet-4-6", "version": "1"},
            },
            "sku": {"name": "GlobalStandard"},
        },
        {
            "properties": {
                "provisioningState": "Succeeded",
                "model": {"format": "Anthropic", "name": "claude-opus-5-5", "version": "2"},
            },
            "sku": {"name": "GlobalStandard"},
        },
        {
            "properties": {
                "provisioningState": "Succeeded",
                "model": {"format": "Anthropic", "name": "claude-opus-5-5", "version": "2"},
            },
            "sku": {"name": "DataZoneStandard"},
        },
        {
            "properties": {
                "provisioningState": "Succeeded",
                "model": {"format": "Anthropic", "name": "claude-sonnet-5-5", "version": "2"},
            },
            "sku": {"name": "GlobalStandard"},
        },
        {
            "properties": {
                "provisioningState": "Succeeded",
                "model": {"format": "Anthropic", "name": "claude-sonnet-5", "version": "2"},
            },
            "sku": {"name": "GlobalStandard"},
        },
        {
            "properties": {
                "provisioningState": "Succeeded",
                "model": {"format": "Anthropic", "name": "claude-haiku-5-5", "version": "2"},
            },
            "sku": {"name": "GlobalStandard"},
        },
    ],
}


class RecordedHTTP:
    """Serve only the two recorded projections; no socket or service calls."""

    def __init__(self, target: assess.Target) -> None:
        self.paths = {
            target.account_path: ACCOUNT_RESPONSE,
            target.account_path + "/deployments": DEPLOYMENTS_RESPONSE,
        }
        self.requests: list[tuple[str, str]] = []

    def request(self, method: str, url: str, **_kwargs: Any) -> SimpleNamespace:
        assert method == "GET"
        path = urlsplit(url).path
        self.requests.append((method, path))
        body = self.paths.get(path)
        if body is None:
            # This denied response is a synthetic stub for unrecorded operations.
            # It prevents unrelated checks from gaining invented positive evidence.
            return SimpleNamespace(status_code=403, json=lambda: {})
        return SimpleNamespace(status_code=200, json=lambda: deepcopy(body))

    def close(self) -> None:
        pass


def recorded_client() -> assess.AuditClient:
    target = assess.Target(
        "11111111-1111-4111-8111-111111111111",
        "synthetic-recording-group", "synthetic-recording-account", "synthetic-recording-project",
    )
    return assess.AuditClient(
        target, http=RecordedHTTP(target), token_provider=lambda _scope: "SYNTHETIC_NONCREDENTIAL",
    )


def test_recorded_collection_envelope_is_parsed_at_the_real_audit_boundary() -> None:
    client = recorded_client()
    account = client.read("account")
    deployments = client.read("deployments")
    assert account.status == deployments.status == "PASS"
    assert account.data == ACCOUNT_RESPONSE
    assert deployments.data == DEPLOYMENTS_RESPONSE["value"]
    calls = [row for row in client.calls if row["method"] != "credential"]
    assert [row["operation"] for row in calls] == ["account", "deployments"]
    assert all(row["httpStatus"] == 200 for row in calls)


@pytest.mark.parametrize("profile,hosting_status", [("workshop", "WARN"), ("regulated", "FAIL")])
def test_recorded_mixed_hosting_and_three_tiers_reach_the_evaluators(
    profile: str, hosting_status: str,
) -> None:
    results = {row["id"]: row for row in assess.evaluate(recorded_client(), profile)}
    assert len(results) == 32
    assert results["RA-F03"]["status"] == "PASS"
    assert results["RA-F04"]["status"] == hosting_status
    assert "Azure=6; Anthropic=1; unknown=0" in results["RA-F04"]["detail"]
    assert results["RA-I01"]["status"] == "PASS"
    assert results["RA-F05"]["status"] == "MANUAL"
    # The recordings establish neither the project nor a complete regional catalog.
    assert results["RA-F01"]["status"] == "MANUAL"
    assert results["RA-F02"]["status"] == "MANUAL"
