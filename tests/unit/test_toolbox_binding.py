"""Notebook 35 must fail before the agent call on a mismatched connection."""

from types import SimpleNamespace

import pytest

from fsi_workshop import toolbox_binding as binding

TARGET = "https://example.invalid/api/projects/demo/toolboxes/fraud/mcp?api-version=v1"


@pytest.fixture
def connection(monkeypatch):
    properties = {
        "category": "RemoteTool",
        "audience": "https://ai.azure.com",
        "target": TARGET,
        "authType": "UserEntraToken",
    }
    monkeypatch.setattr(binding, "toolbox_mcp_url", lambda name: TARGET)
    monkeypatch.setattr(binding, "_connection_properties", lambda resource_id: properties)
    metadata = SimpleNamespace(
        id="/subscriptions/mock/connections/fraud",
        type="RemoteTool",
        target=TARGET,
        credentials=SimpleNamespace(type="UserEntraToken"),
    )
    return metadata, properties


@pytest.mark.parametrize(
    "kind", ["UserEntraToken", "AgenticIdentityToken", "AgenticIdentityToken_Preview", "AAD"]
)
def test_matching_entra_metadata(connection, kind):
    metadata, properties = connection
    metadata.credentials.type = SimpleNamespace(value=kind)
    properties["authType"] = kind.removesuffix("_Preview")
    assert binding.check_toolbox_connection(metadata, "fraud") == kind


@pytest.mark.parametrize("kind", ["ApiKey", "CustomKeys", "None", "OAuth2", None])
def test_rejects_other_credentials(connection, kind):
    metadata, properties = connection
    metadata.credentials.type = properties["authType"] = kind
    with pytest.raises(ValueError, match="Entra"):
        binding.check_toolbox_connection(metadata, "fraud")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("target", TARGET.removesuffix("?api-version=v1")),
        ("category", "CognitiveSearch"),
        ("audience", "https://example.invalid"),
        ("authType", "CustomKeys"),
    ],
)
def test_rejects_wrong_arm_metadata(connection, field, value):
    metadata, properties = connection
    properties[field] = value
    with pytest.raises(ValueError):
        binding.check_toolbox_connection(metadata, "fraud")


@pytest.mark.parametrize(("field", "value"), [("target", TARGET + "2"), ("type", "RemoteA2A")])
def test_rejects_wrong_sdk_metadata(connection, field, value):
    metadata, _ = connection
    setattr(metadata, field, value)
    with pytest.raises(ValueError):
        binding.check_toolbox_connection(metadata, "fraud")
