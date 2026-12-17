"""Read-only checks for notebook 35, before registering an agent."""

from __future__ import annotations

from typing import Any

import httpx

from .auth import ARM_SCOPE, token_provider
from .foundry_agents import toolbox_mcp_url


def _connection_properties(resource_id: str) -> dict[str, Any]:
    """The Projects SDK omits the audience. Read ARM metadata without listing secrets."""
    if not resource_id.lower().startswith("/subscriptions/"):
        raise ValueError("Expected a project connection resource ID.")
    response = httpx.get(
        f"https://management.azure.com{resource_id}",
        params={"api-version": "2026-11-01"},
        headers={"Authorization": "Bearer " + token_provider(ARM_SCOPE)()},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["properties"]


def check_toolbox_connection(connection: Any, toolbox: str) -> str:
    """Verify both views of the RemoteTool binding and return the SDK credential type."""
    credentials = getattr(connection, "credentials", None)
    kind = getattr(credentials, "type", None)
    auth = getattr(kind, "value", kind)
    allowed = {"UserEntraToken", "AgenticIdentityToken", "AgenticIdentityToken_Preview", "AAD"}
    if auth not in allowed:
        raise ValueError("The Toolbox connection must use Entra authentication.")
    category = getattr(connection.type, "value", connection.type)
    if category not in {"RemoteTool", "RemoteTool_Preview"}:
        raise ValueError("Expected a RemoteTool project connection.")
    target = toolbox_mcp_url(toolbox)
    if connection.target != target:
        raise ValueError("The connection target must match the toolbox MCP endpoint.")
    props = _connection_properties(connection.id)
    if props.get("audience") != "https://ai.azure.com":
        raise ValueError("The RemoteTool audience must be https://ai.azure.com.")
    if (
        props.get("category") != "RemoteTool"
        or props.get("target") != target
        or props.get("authType") != auth.removesuffix("_Preview")
    ):
        raise ValueError("The ARM and Foundry connection metadata disagree.")
    return auth
