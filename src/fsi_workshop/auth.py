"""Microsoft Entra ID authentication for Claude on Foundry.

Design decision: every executable lab authenticates with Entra ID. There is no
API-key path in learner-facing code.

Two reasons, and the second is the one that matters in a bank:

1. The workshop reference resource has ``disableLocalAuth: true``. API keys are
   not merely discouraged there, they are rejected at the platform.
2. A learner who copies an API-key snippet out of a workshop has learned the
   wrong habit. Keyless is the pattern their security review will demand.

The API-key alternative is documented for comparison in
``docs/authentication.md`` and is never distributed in code.

Token lifetime
--------------
Entra access tokens expire in roughly one hour. A workshop session, a notebook
kernel, and an agent loop all outlive that. Capturing a token string once and
reusing it produces a 401 partway through a lab that "was working a minute ago",
which is one of the most expensive failure modes to debug live. Everything here
therefore hands out a *callable provider* that re-acquires on demand, never a
token string.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from functools import lru_cache
from typing import Protocol

from azure.identity import (
    AzureCliCredential,
    ChainedTokenCredential,
    DefaultAzureCredential,
    get_bearer_token_provider,
)

from fsi_workshop.azcli import az_json

# Scope used for data-plane inference against the Foundry Anthropic endpoint
# and for Foundry project surfaces such as Toolbox-over-MCP. Probed on
# 2026-12-14 against `.../anthropic/v1/messages` on Claude 5.5 Hosted on Azure:
# see docs/probes/claude-foundry-2026-12-14.md.
FOUNDRY_SCOPE = "https://ai.azure.com/.default"
FOUNDRY_PROJECT_SCOPE = FOUNDRY_SCOPE

# The older Cognitive Services audience. The same probe shows Foundry still
# accepts it for inference, so it stays as a documented fallback for resources
# that have not moved to the Foundry audience. New code uses FOUNDRY_SCOPE.
COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"

# Azure Resource Manager, used only for control-plane preflight checks
# (listing deployments, reading quota). Never for inference.
ARM_SCOPE = "https://management.azure.com/.default"


class TokenProvider(Protocol):
    """A zero-argument callable returning a currently-valid bearer token."""

    def __call__(self) -> str: ...


def get_credential() -> ChainedTokenCredential:
    """Use the selected CLI subscription without falling back to a different identity."""
    return _credential(
        os.getenv("AZURE_SUBSCRIPTION_ID", "").strip(),
        os.getenv("AZURE_TENANT_ID", "").strip(),
        os.getenv("WORKSHOP_AZURE_CLI_TIMEOUT", "180"),
    )


@lru_cache(maxsize=1)
def _credential(subscription: str, tenant_id: str, timeout_value: str) -> ChainedTokenCredential:
    timeout_error = "WORKSHOP_AZURE_CLI_TIMEOUT must be an integer from 10 to 600 seconds."
    try:
        cli_timeout = int(timeout_value)
    except ValueError as exc:
        raise ValueError(timeout_error) from exc
    if not 10 <= cli_timeout <= 600:
        raise ValueError(timeout_error)
    if subscription:
        # az get-access-token rejects --tenant together with --subscription.
        ok, account = az_json("account", "show", "--subscription", subscription, timeout=cli_timeout)
        if (not ok or not isinstance(account, dict) or account.get("state") != "Enabled"
                or str(account.get("id", "")).lower() != subscription.lower()):
            raise ValueError("Verify AZURE_SUBSCRIPTION_ID and sign in to the enabled workshop subscription.")
        if tenant_id and str(account.get("tenantId", "")).lower() != tenant_id.lower():
            raise ValueError("The selected subscription's tenant does not match AZURE_TENANT_ID.")
        return ChainedTokenCredential(AzureCliCredential(subscription=subscription, process_timeout=cli_timeout))
    return ChainedTokenCredential(
        AzureCliCredential(tenant_id=tenant_id, process_timeout=cli_timeout),
        DefaultAzureCredential(exclude_interactive_browser_credential=True),
    )


def token_provider(scope: str = FOUNDRY_SCOPE) -> Callable[[], str]:
    """Return a refreshing bearer-token provider for ``scope``.

    Pass the returned callable to ``AnthropicFoundry(azure_ad_token_provider=...)``
    or to an Agent Framework client. Do not call it once and store the result.
    """
    return get_bearer_token_provider(get_credential(), scope)


def acquire_token(scope: str = FOUNDRY_SCOPE) -> str:
    """Acquire a single token. For preflight assertions only.

    Deliberately not used to configure clients - see the module docstring on
    token lifetime.
    """
    return get_credential().get_token(scope).token


# Variables the Claude Code runtime (and so the Agent SDK) would read as a static
# credential or a generic endpoint. In native Foundry mode none of them may be
# set: a value here overrides the Entra path or sends traffic elsewhere. The
# runtime checks ``ANTHROPIC_FOUNDRY_AUTH_TOKEN`` *before* it builds its
# refreshing Azure credential, so an inherited one silently brings back the
# token that expires an hour into a lab.
AGENT_SDK_FORBIDDEN_VARS = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_FOUNDRY_API_KEY",
    "ANTHROPIC_FOUNDRY_AUTH_TOKEN",
    "ANTHROPIC_SMALL_FAST_MODEL",
)

# Optional Azure CLI profile folder for the Agent SDK child process only. Point it
# at a profile signed in with ``az login --tenant <AZURE_TENANT_ID>``; it becomes
# the child's ``AZURE_CONFIG_DIR``. See ``agent_sdk_env``.
AGENT_SDK_AZURE_CONFIG_DIR_VAR = "WORKSHOP_AGENT_SDK_AZURE_CONFIG_DIR"

# A service principal or workload identity in the environment is picked before the
# CLI by the runtime's DefaultAzureCredential, and those credentials do honour
# AZURE_TENANT_ID. The CLI tenant check is then irrelevant.
_ENV_CREDENTIAL_VARS = ("AZURE_CLIENT_SECRET", "AZURE_CLIENT_CERTIFICATE_PATH", "AZURE_FEDERATED_TOKEN_FILE")


def cli_default_tenant(config_dir: str | None = None) -> str | None:
    """Tenant of the default subscription in an Azure CLI profile, or None.

    Reads ``azureProfile.json`` directly (no ``az`` process, so it is instant).
    None means "unknown": no profile (managed identity, a container) or a file
    this function cannot read. Never raises.
    """
    import json
    from pathlib import Path

    folder = Path(config_dir or os.getenv("AZURE_CONFIG_DIR") or Path.home() / ".azure")
    try:
        profile = json.loads((folder / "azureProfile.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    for sub in profile.get("subscriptions", []):
        if sub.get("isDefault"):
            return (sub.get("tenantId") or "").strip() or None
    return None


def agent_sdk_env(*, set_process: bool = False, check_tenant: bool = True) -> dict[str, str]:
    """Return the environment for Claude Code / the Agent SDK in native Foundry mode.

    ``CLAUDE_CODE_USE_FOUNDRY=1`` makes the bundled Claude Code runtime call
    Foundry itself and authenticate through the Azure credential chain
    (``az login``, managed identity), refreshing tokens as it goes. So there is
    no static ``ANTHROPIC_AUTH_TOKEN`` to mint and expire, and no generic
    ``ANTHROPIC_BASE_URL``.

    The three ``ANTHROPIC_DEFAULT_*_MODEL`` variables pin the harness's opus,
    sonnet and haiku aliases to deployment names that exist in this resource,
    resolved from the ``opus``, ``sonnet`` and ``small`` roles in
    ``config/models.yaml``. Without them the harness asks for its own default
    model names, which are not deployment names.

    ``ANTHROPIC_FOUNDRY_RESOURCE`` is used when the config names a resource;
    otherwise ``ANTHROPIC_FOUNDRY_BASE_URL``. Never both: the runtime treats
    them as mutually exclusive, like the Python SDK. With ``set_process=True``
    the other locator is removed from ``os.environ`` too.

    Tenant. The runtime's Azure CLI credential takes no tenant: it asks ``az``
    for a token in the CLI profile's *default* tenant and ignores
    ``AZURE_TENANT_ID`` (the Python ``get_credential`` pins it; the native
    runtime cannot). When ``WORKSHOP_AGENT_SDK_AZURE_CONFIG_DIR`` is set it
    becomes the child's ``AZURE_CONFIG_DIR``, so a dedicated profile signed in
    with ``az login --tenant <AZURE_TENANT_ID>`` serves the Agent SDK without
    changing your everyday CLI default. With ``check_tenant`` (the default), a
    readable profile whose default tenant differs from ``AZURE_TENANT_ID``
    raises here, instead of a ``400 Token tenant ... does not match resource
    tenant`` from inside the agent loop.
    """
    from fsi_workshop.config import get_config

    _, cfg = get_config()
    env = {
        "CLAUDE_CODE_USE_FOUNDRY": "1",
        "ANTHROPIC_DEFAULT_OPUS_MODEL": cfg.role("opus").deployment,
        "ANTHROPIC_DEFAULT_SONNET_MODEL": cfg.role("sonnet").deployment,
        "ANTHROPIC_DEFAULT_HAIKU_MODEL": cfg.role("small").deployment,
        "ANTHROPIC_MODEL": cfg.role("opus").deployment,
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    }
    if cfg.foundry.resource:
        env["ANTHROPIC_FOUNDRY_RESOURCE"] = cfg.foundry.resource
        stale_locator = "ANTHROPIC_FOUNDRY_BASE_URL"
    else:
        env["ANTHROPIC_FOUNDRY_BASE_URL"] = cfg.foundry.anthropic_base_url
        stale_locator = "ANTHROPIC_FOUNDRY_RESOURCE"

    sdk_config_dir = os.getenv(AGENT_SDK_AZURE_CONFIG_DIR_VAR, "").strip()
    if sdk_config_dir:
        env["AZURE_CONFIG_DIR"] = sdk_config_dir
    if check_tenant:
        _check_native_tenant(sdk_config_dir or None)

    if set_process:
        for name in AGENT_SDK_FORBIDDEN_VARS:
            os.environ.pop(name, None)
        os.environ.pop(stale_locator, None)
        os.environ.update(env)
    return env


def _check_native_tenant(config_dir: str | None) -> None:
    wanted = os.getenv("AZURE_TENANT_ID", "").strip().lower()
    if not wanted or any(os.getenv(n, "").strip() for n in _ENV_CREDENTIAL_VARS):
        return
    actual = (cli_default_tenant(config_dir) or "").lower()
    if actual and actual != wanted:
        raise RuntimeError(
            "The Agent SDK's native Foundry mode signs in with the Azure CLI's "
            "default tenant, which is not AZURE_TENANT_ID, so Foundry would answer "
            "'400 Token tenant ... does not match resource tenant'. Either run "
            "`az login --tenant <AZURE_TENANT_ID>`, or keep your CLI default and set "
            f"{AGENT_SDK_AZURE_CONFIG_DIR_VAR} to a separate folder signed in with "
            "`AZURE_CONFIG_DIR=<folder> az login --tenant <AZURE_TENANT_ID>`. "
            "See docs/09-agent-sdk.md."
        )


def redact_token(token: str) -> str:
    """Render a token safely for a preflight report.

    Reports get pasted into chat and screen-shared during a workshop. A token is
    a bearer credential: possession is sufficient. Report presence only.
    """
    return "<obtained, redacted>" if token else "<none>"


def describe_identity() -> dict[str, str]:
    """Best-effort description of the signed-in identity, without secrets.

    Reads the unverified payload of the token purely to display *which* account
    is in use. This is a human-readable convenience for the preflight report and
    is never used for an access decision.
    """
    import base64
    import json

    try:
        token = acquire_token(ARM_SCOPE)
    except Exception as exc:  # noqa: BLE001 - preflight reports the reason
        return {"status": "unavailable", "error": type(exc).__name__, "detail": str(exc)}

    try:
        payload_b64 = token.split(".")[1]
        payload_b64 += "=" * (-len(payload_b64) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload_b64))
    except Exception:  # noqa: BLE001 - non-JWT token is not an error here
        return {"status": "ok", "identity": "<opaque token>"}

    return {
        "status": "ok",
        "identity": (
            claims.get("upn")
            or claims.get("preferred_username")
            or claims.get("appid", "")
        ),
        "tenant_id": claims.get("tid", ""),
        "object_id": claims.get("oid", ""),
    }


def assert_no_key_credentials() -> None:
    """Fail if a Foundry key/token variable would override the Entra path.

    Imported by labs as a one-line guard so that a learner who exported a key in
    a previous session finds out immediately rather than silently bypassing the
    keyless path for the whole workshop.
    """
    from fsi_workshop.config import FORBIDDEN_CREDENTIAL_VARS

    leaked = [n for n in FORBIDDEN_CREDENTIAL_VARS if os.getenv(n, "").strip()]
    if leaked:
        raise RuntimeError(
            "Entra-only auth is required but these variables hold a value and "
            f"take precedence over it: {', '.join(leaked)}. "
            "Unset them and restart the kernel or shell. "
            "See docs/authentication.md."
        )
