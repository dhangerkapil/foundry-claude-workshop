"""Readiness decisions and privacy using explicitly synthetic offline fixtures.

These responses model adverse and successful API shapes. They are not recordings
of a tenant and do not establish live service compatibility.
"""

from __future__ import annotations

import base64
import json
import os
import sys
from copy import deepcopy
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

from fsi_workshop import assess

ROOT = Path(__file__).resolve().parents[2]
SUBSCRIPTION = "11111111-1111-4111-8111-111111111111"
HUMAN = "22222222-2222-4222-8222-222222222222"
OTHER = "33333333-3333-4333-8333-333333333333"
EXPECTED_IDS = {
    *(f"RA-F{i:02d}" for i in range(1, 9)),
    *(f"RA-I{i:02d}" for i in range(1, 5)),
    *(f"RA-N{i:02d}" for i in range(1, 4)),
    "RA-S01",
    *(f"RA-G{i:02d}" for i in range(1, 6)),
    *(f"RA-O{i:02d}" for i in range(1, 5)),
    "RA-R01", "RA-R02", "RA-K01", "RA-C01", "RA-T01", "RA-T02", "RA-E01",
}


def target(**overrides: str) -> assess.Target:
    return assess.Target(**{
        "subscription": SUBSCRIPTION,
        "resource_group": "fsiws-synthetic-group",
        "account": "fsiws-synthetic-account",
        "project": "fsiws-synthetic-project",
        "principal_id": HUMAN,
        **overrides,
    })


class FixtureClient(assess.AuditClient):
    """Inject outcomes while retaining the public target/hash/export contract."""

    def __init__(self, values: dict[str, Any], **kwargs: Any) -> None:
        super().__init__(kwargs.pop("target", target()), **kwargs)
        self.values = deepcopy(values)

    def read(self, name: str) -> assess.Outcome:
        if name not in self.values:
            return assess.Outcome(status="MANUAL", reason="Synthetic fixture omits this evidence.")
        value = self.values[name]
        return value if isinstance(value, assess.Outcome) else assess.Outcome(data=value)

    def hosted_versions(self) -> assess.Outcome:
        return self.read("hosted_versions")


def rows(values: dict[str, Any], *, profile: str = "workshop",
         selected: assess.Target | None = None) -> dict[str, dict[str, Any]]:
    client = FixtureClient(values, target=selected or target())
    result = assess.evaluate(client, profile)
    assert len(result) == 32
    assert {row["id"] for row in result} == EXPECTED_IDS
    return {row["id"]: row for row in result}


def deployments(version: str = "2", state: str = "Succeeded") -> list[dict[str, Any]]:
    return [{
        "name": f"synthetic-{tier}-deployment",
        "sku": {"name": "GlobalStandard"},
        "properties": {
            "provisioningState": state,
            "model": {"format": "Anthropic", "name": f"claude-{tier}-5-5", "version": version},
        },
    } for tier in ("opus", "sonnet", "haiku")]


def assignment(*, principal: str = HUMAN, role: str = assess.FOUNDRY_USER,
               scope: str | None = None, condition: str | None = None) -> dict[str, Any]:
    return {"properties": {
        "principalId": principal,
        "roleDefinitionId": f"/subscriptions/{SUBSCRIPTION}/providers/Microsoft.Authorization/roleDefinitions/{role}",
        "scope": scope or target().account_path,
        "condition": condition,
    }}


def test_all_32_checks_remain_unknown_when_evidence_is_unavailable() -> None:
    result = rows({})
    assert not any(row["status"] == "PASS" for row in result.values())
    assert {row["status"] for row in result.values()} <= set(assess.STATUSES)


@pytest.mark.parametrize("status", ["MANUAL", "ERROR", "SKIP"])
def test_unavailable_account_evidence_is_not_reinterpreted_as_a_posture_pass(status: str) -> None:
    result = rows({"account": assess.Outcome(status=status, reason="Unavailable fixture")})
    assert result["RA-I01"]["status"] == status
    assert result["RA-F01"]["status"] == status


def test_dry_run_never_uses_credentials_or_network() -> None:
    def forbidden(*_args: Any, **_kwargs: Any) -> Any:
        pytest.fail("dry run attempted credential acquisition or network access")

    class ForbiddenHTTP:
        request = staticmethod(forbidden)

        def close(self) -> None:
            pass

    client = assess.AuditClient(target(), dry_run=True, token_provider=forbidden, http=ForbiddenHTTP())
    report = assess.run_assessment(target(), dry_run=True, client=client, root=ROOT)
    assert report["dryRun"] is True
    assert len(report["checks"]) == 32
    assert report["summary"]["SKIP"] == 32
    assert report["apiCalls"] == []
    assert "smoke" not in report


@pytest.mark.parametrize("version,profile,expected", [
    ("2", "workshop", "PASS"), ("2", "regulated", "PASS"),
    ("1", "workshop", "WARN"), ("1", "regulated", "FAIL"),
    ("5.5", "workshop", "MANUAL"), ("", "regulated", "MANUAL"),
])
def test_hosting_uses_model_version_not_deployment_label(
    version: str, profile: str, expected: str,
) -> None:
    result = rows({"deployments": deployments(version)}, profile=profile)
    assert result["RA-F04"]["status"] == expected


def test_deployed_tiers_need_successful_provisioning() -> None:
    result = rows({"deployments": deployments(state="Failed")})
    assert result["RA-F03"]["status"] != "PASS"


def test_regional_models_use_top_level_model_metadata() -> None:
    # Models-List shape differs from deployments: no properties wrapper or name.
    model_list = [{"kind": "AIServices", "skuName": "GlobalStandard", "model": {
        "format": "Anthropic", "name": "claude-sonnet-5-5", "version": "2"}}]
    assert rows({"models": model_list})["RA-F02"]["status"] == "PASS"
    model_list[0]["model"] = {"format": "OpenAI", "name": "unrelated-model"}
    assert rows({"models": model_list})["RA-F02"]["status"] == "FAIL"


def test_deployment_name_does_not_prove_a_claude_tier() -> None:
    values = deployments()
    for row in values:
        row["name"] = row["properties"]["model"]["name"]
        row["properties"]["model"] = {"format": "OpenAI", "name": "synthetic-gpt", "version": "2"}
    assert rows({"deployments": values})["RA-F03"]["status"] == "FAIL"


@pytest.mark.parametrize("local,profile,expected", [
    (True, "workshop", "PASS"), (True, "regulated", "PASS"),
    (False, "workshop", "WARN"), (False, "regulated", "FAIL"),
    (None, "workshop", "MANUAL"), (None, "regulated", "MANUAL"),
])
def test_local_auth_profiles_do_not_treat_missing_boolean_as_disabled(
    local: bool | None, profile: str, expected: str,
) -> None:
    result = rows({"account": {"properties": {"disableLocalAuth": local}}}, profile=profile)
    assert result["RA-I01"]["status"] == expected


def test_rbac_matches_the_selected_human() -> None:
    assert rows({"roles": [assignment()]})["RA-I02"]["status"] == "PASS"
    assert rows({"roles": [assignment(principal=OTHER)]})["RA-I02"]["status"] != "PASS"


@pytest.mark.parametrize("role", [
    "8e3af657-a8ff-443c-a75c-2fe8c4bcb635",  # Owner
    "b24988ac-6180-42a0-ab88-20f7382dd24c",  # Contributor
])
def test_management_roles_do_not_prove_inference_permission(role: str) -> None:
    assert rows({"roles": [assignment(role=role)]})["RA-I02"]["status"] != "PASS"


def test_conditional_or_wrong_scope_grants_do_not_prove_direct_inference_access() -> None:
    scoped = assignment(scope=target().account_path + "/projects/synthetic-other-project")
    conditioned = assignment(condition="synthetic condition not evaluated")
    assert rows({"roles": [scoped]})["RA-I02"]["status"] != "PASS"
    assert rows({"roles": [conditioned]})["RA-I02"]["status"] != "PASS"


def test_missing_human_identity_is_not_matched_to_an_arbitrary_grant() -> None:
    result = rows({"roles": [assignment()]}, selected=target(principal_id=""))
    assert result["RA-I02"]["status"] != "PASS"


def test_every_hosted_runtime_principal_needs_its_own_account_scope_grant() -> None:
    values = {"roles": [assignment(principal=HUMAN)], "hosted_versions": [
        {"definition": {"kind": "hosted"}, "instance_identity": {"principal_id": HUMAN}},
        {"definition": {"kind": "hosted"}, "instance_identity": {"principal_id": OTHER}},
    ]}
    assert rows(values)["RA-I03"]["status"] != "PASS"
    values["roles"].append(assignment(principal=OTHER))
    assert rows(values)["RA-I03"]["status"] == "PASS"


def test_project_identity_cannot_substitute_for_a_hosted_runtime_identity() -> None:
    values = {"roles": [assignment()], "project": {"identity": {"principalId": HUMAN}},
              "hosted_versions": [{"definition": {"kind": "hosted"}}]}
    assert rows(values)["RA-I03"]["status"] != "PASS"


def test_rai_policy_reference_is_compared_by_full_account_resource_id() -> None:
    policy_id = target().account_path + "/raiPolicies/Microsoft.DefaultV2"
    definition = {"kind": "hosted", "rai_config": {"rai_policy_name": policy_id}}
    values = {"hosted_versions": [{"definition": definition}],
              "rai_policies": [{"id": policy_id, "name": "Microsoft.DefaultV2"}]}
    # Attachment existence is established; enforcement remains a manual review.
    assert rows(values)["RA-N03"]["status"] == "MANUAL"
    values["rai_policies"][0]["id"] = policy_id.replace("fsiws-synthetic-account", "synthetic-other-account")
    assert rows(values)["RA-N03"]["status"] == "FAIL"


@pytest.mark.parametrize("config", [None, {}, {"rai_policy_name": "missing-policy"}])
def test_missing_or_dangling_rai_attachment_fails_readiness(config: Any) -> None:
    values = {"hosted_versions": [{"definition": {"kind": "hosted", "rai_config": config}}],
              "rai_policies": []}
    assert rows(values)["RA-N03"]["status"] == "FAIL"


def test_application_acl_fields_do_not_prove_native_permission_filtering() -> None:
    schema = {"fields": [{"name": "acl_groups", "type": "Collection(Edm.String)", "filterable": True}]}
    assert rows({"index": schema})["RA-R02"]["status"] != "PASS"


def test_native_permission_filter_needs_both_index_and_field_settings() -> None:
    schema = {"permissionFilterOption": "enabled", "fields": [
        {"name": "principals", "permissionFilter": "groupIds", "filterable": True},
    ]}
    assert rows({"index": schema})["RA-R02"]["status"] == "PASS"
    schema["fields"][0]["filterable"] = False
    assert rows({"index": schema})["RA-R02"]["status"] != "PASS"


def test_global_sku_is_not_a_residency_attestation() -> None:
    assert rows({"deployments": deployments()})["RA-F05"]["status"] == "MANUAL"


def test_enabled_subscription_does_not_prove_marketplace_terms() -> None:
    assert rows({"subscription": {"state": "Enabled"}})["RA-F07"]["status"] == "MANUAL"


def test_empty_cost_tag_values_do_not_pass() -> None:
    account = {"tags": {"owner": "", "costcenter": " ", "environment": ""}}
    assert rows({"account": account})["RA-G05"]["status"] != "PASS"


def test_private_endpoint_must_be_approved_and_public_access_disabled() -> None:
    values = {"account": {"properties": {"publicNetworkAccess": "Disabled"}},
              "private_endpoints": [{"properties": {"privateLinkServiceConnectionState": {"status": "Pending"}}}]}
    assert rows(values, profile="regulated")["RA-N01"]["status"] == "FAIL"
    values["private_endpoints"][0]["properties"]["privateLinkServiceConnectionState"]["status"] = "Approved"
    assert rows(values)["RA-N01"]["status"] == "PASS"


def test_policy_or_connector_presence_does_not_prove_effective_controls() -> None:
    result = rows({"policies": [{"name": "synthetic-policy"}], "siem": [{"name": "synthetic-connector"}]})
    assert all(result[check]["status"] == "MANUAL" for check in ("RA-G01", "RA-G02", "RA-G03", "RA-G04", "RA-T02", "RA-E01"))


def test_diagnostic_configuration_needs_enabled_logs_and_destination() -> None:
    diagnostic = {"properties": {"logs": [{"enabled": True}]}}
    assert rows({"diagnostics": [diagnostic]})["RA-O03"]["status"] != "PASS"
    diagnostic["properties"]["workspaceId"] = "synthetic-workspace-id"
    assert rows({"diagnostics": [diagnostic]})["RA-O03"]["status"] == "PASS"


def test_unrelated_alerts_do_not_satisfy_account_monitoring() -> None:
    alert = {"properties": {"enabled": True, "scopes": [target().account_path + "-other"],
                            "actions": [{"actionGroupId": "synthetic-action-group"}]}}
    assert rows({"alerts": [alert]})["RA-O04"]["status"] != "PASS"
    alert["properties"]["scopes"] = [target().account_path]
    assert rows({"alerts": [alert]})["RA-O04"]["status"] == "PASS"


def test_every_check_is_mapped_to_a_catalog_task() -> None:
    tasks = assess.catalog_mapping(ROOT)
    observed = {check for task in tasks.values() for check in task.get("checks", [])}
    assert EXPECTED_IDS <= observed


def test_missing_catalog_mapping_fails_before_any_request(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="map every readiness check"):
        assess.run_assessment(target(), root=tmp_path, dry_run=True)


def test_export_omits_identifiers_response_bodies_tags_and_credentials() -> None:
    private = "SYNTHETIC_PRIVATE_RESPONSE_VALUE"
    values = {"account": {"properties": {"disableLocalAuth": True},
                           "tags": {"owner": "synthetic-owner@example.invalid", "costcenter": private,
                                    "environment": "synthetic-customer"}},
              "agents": [{"name": "synthetic-private-agent", "definition": {
                  "kind": "prompt", "instructions": private,
                  "environment_variables": {"TOKEN": "SYNTHETIC_ACCESS_TOKEN"}}}]}
    client = FixtureClient(values)
    report = assess.export_report(client, assess.evaluate(client), assess.catalog_mapping(ROOT), "workshop")
    exported = json.dumps(report)
    for sensitive in (SUBSCRIPTION, HUMAN, client.target.account, client.target.project,
                      client.target.resource_group, private, "synthetic-private-agent",
                      "synthetic-owner@example.invalid", "SYNTHETIC_ACCESS_TOKEN"):
        assert sensitive not in exported
    assert report["scope"]["subscriptionHash"].startswith("hmac-sha256:")
    assert "salt" not in report


def test_identifier_hashes_correlate_within_one_export_but_not_between_runs() -> None:
    first, second = assess.AuditClient(target()), assess.AuditClient(target())
    assert first.identifier(HUMAN) == first.identifier(HUMAN)
    assert first.identifier(HUMAN) != second.identifier(HUMAN)


def test_board_import_is_notes_only_with_bounded_notes_and_reviewable_suggestions() -> None:
    client = assess.AuditClient(target())
    checks = [{"id": "RA-I01", "status": "PASS", "detail": "Observed. " * 300},
              {"id": "RA-F03", "status": "FAIL", "detail": "Missing tier."}]
    tasks = {
        "FND-001": {"id": "FND-001", "pillar": "foundations", "checks": ["RA-I01"], "zt_refs": ["AI_000"]},
        "FND-002": {"id": "FND-002", "pillar": "foundations", "checks": ["RA-F03"]},
    }
    report = assess.export_report(client, checks, tasks, "workshop")
    overrides = report["workshopImport"]["configuration"]["pillars"]["foundations"]["taskOverrides"]
    assert overrides["FND-001"]["suggestedStatus"] == "completed"
    assert overrides["FND-002"]["suggestedStatus"] == "not-started"
    assert all(row["status"] == "not-reviewed" and len(row["notes"]) <= 1000 for row in overrides.values())
    assert checks[0]["taskIds"] == ["FND-001"]
    assert checks[0]["ztRefs"] == ["AI_000"]
    assert checks[1]["ztRefs"] == []


@pytest.mark.parametrize("field,value", [
    ("account", "evil.invalid/steal"), ("project", "../another-project"),
    ("resource_group", "group?token=secret"), ("search", "a.search.windows.net@evil.invalid"),
    ("subscription", "not-a-uuid"), ("principal_id", "synthetic@example.invalid"),
])
def test_target_rejects_url_path_and_identity_injection(field: str, value: str) -> None:
    with pytest.raises(ValueError):
        target(**{field: value})


def synthetic_jwt(claims: Any) -> str:
    """Unsigned, noncredential fixture for the local tenant-claim sanity check."""
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"SYNTHETIC_HEADER.{payload}.SYNTHETIC_SIGNATURE"


def install_fake_cli(monkeypatch: pytest.MonkeyPatch, result: str | Exception) -> dict[str, Any]:
    """Replace the lazy identity import; no real Azure SDK or CLI is invoked."""
    observed: dict[str, Any] = {"constructors": [], "audiences": [], "telemetry": []}

    class FakeCredential:
        def __init__(self, **kwargs: Any) -> None:
            observed["constructors"].append(kwargs)

        def get_token(self, audience: str) -> SimpleNamespace:
            observed["audiences"].append(audience)
            observed["telemetry"].append(os.environ.get("AZURE_CORE_COLLECT_TELEMETRY"))
            if isinstance(result, Exception):
                raise result
            return SimpleNamespace(token=result)

    identity = ModuleType("azure.identity")
    identity.AzureCliCredential = FakeCredential
    monkeypatch.setitem(sys.modules, "azure.identity", identity)
    return observed


class AuthHTTP:
    """Record dispatch while preventing every real network operation."""

    def __init__(self) -> None:
        self.headers: list[dict[str, str]] = []

    def request(self, _method: str, _url: str, **kwargs: Any) -> SimpleNamespace:
        self.headers.append(kwargs["headers"])
        return SimpleNamespace(status_code=200, json=lambda: {"properties": {}})

    def close(self) -> None:
        pass


@pytest.mark.parametrize("previous", [None, "yes", "no", "synthetic-original-setting"])
def test_cli_auth_selects_subscription_only_checks_tenant_and_restores_environment(
    monkeypatch: pytest.MonkeyPatch, previous: str | None,
) -> None:
    tenant = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    token = synthetic_jwt({"tid": tenant.upper(), "private": "SYNTHETIC_PRIVATE_CLAIM"})
    observed = install_fake_cli(monkeypatch, token)
    if previous is None:
        monkeypatch.delenv("AZURE_CORE_COLLECT_TELEMETRY", raising=False)
    else:
        monkeypatch.setenv("AZURE_CORE_COLLECT_TELEMETRY", previous)
    http = AuthHTTP()
    audit = assess.AuditClient(target(tenant=tenant), http=http, auth_timeout=77)
    assert audit.read("account").status == "PASS"
    assert audit.read("project").status == "PASS"
    assert observed["constructors"] == [{"subscription": SUBSCRIPTION, "process_timeout": 77}]
    assert observed["audiences"] == [assess.ARM_SCOPE]
    assert observed["telemetry"] == ["no"]
    assert os.environ.get("AZURE_CORE_COLLECT_TELEMETRY") == previous
    assert len(http.headers) == 2
    assert http.headers[0]["Authorization"] == "Bearer " + token
    exported = json.dumps(assess.export_report(audit, [], {}, "workshop"))
    assert token not in exported
    assert tenant not in exported.lower()
    assert "SYNTHETIC_PRIVATE_CLAIM" not in exported
    assert "SYNTHETIC_SIGNATURE" not in exported


@pytest.mark.parametrize("bad_token", [
    synthetic_jwt({"tid": OTHER}),
    synthetic_jwt({}),
    synthetic_jwt({"tid": None}),
    synthetic_jwt(["SYNTHETIC_MALFORMED_CLAIMS"]),
    "SYNTHETIC_NOT_A_JWT",
    "SYNTHETIC_HEADER.invalid-json.SYNTHETIC_SIGNATURE",
])
def test_cli_auth_rejects_wrong_missing_or_malformed_tenant_before_network(
    monkeypatch: pytest.MonkeyPatch, bad_token: str,
) -> None:
    observed = install_fake_cli(monkeypatch, bad_token)
    monkeypatch.setenv("AZURE_CORE_COLLECT_TELEMETRY", "synthetic-prior-value")
    http = AuthHTTP()
    audit = assess.AuditClient(target(tenant="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"), http=http)
    first = audit.read("account")
    second = audit.read("project")
    assert first.status == second.status == "MANUAL"
    assert not http.headers
    assert observed["audiences"] == [assess.ARM_SCOPE]
    assert observed["telemetry"] == ["no"]
    assert os.environ["AZURE_CORE_COLLECT_TELEMETRY"] == "synthetic-prior-value"
    exported = json.dumps(assess.export_report(audit, [], {}, "workshop"))
    assert bad_token not in exported
    assert "SYNTHETIC_SIGNATURE" not in exported
    assert OTHER not in exported
    assert audit.calls == [{"operation": "authentication", "audience": assess.ARM_SCOPE,
                            "result": "unavailable", "method": "credential"}]


@pytest.mark.parametrize("previous", [None, "yes"])
def test_cli_credential_failure_restores_telemetry_and_exports_no_exception_text(
    monkeypatch: pytest.MonkeyPatch, previous: str | None,
) -> None:
    observed = install_fake_cli(monkeypatch, RuntimeError("SYNTHETIC_TOKEN SYNTHETIC_PRIVATE_TENANT"))
    if previous is None:
        monkeypatch.delenv("AZURE_CORE_COLLECT_TELEMETRY", raising=False)
    else:
        monkeypatch.setenv("AZURE_CORE_COLLECT_TELEMETRY", previous)
    http = AuthHTTP()
    audit = assess.AuditClient(target(tenant="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"), http=http)
    outcome = audit.read("account")
    assert outcome.status == "MANUAL"
    assert not http.headers
    assert observed["telemetry"] == ["no"]
    assert os.environ.get("AZURE_CORE_COLLECT_TELEMETRY") == previous
    exported = json.dumps(assess.export_report(audit, [], {}, "workshop")) + outcome.reason
    assert "SYNTHETIC_TOKEN" not in exported
    assert "SYNTHETIC_PRIVATE_TENANT" not in exported
