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

# Scope used for data-plane inference against the Foundry Anthropic endpoint.
# Verified working against `.../anthropic/v1/messages`.
COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"

# Scope used by Foundry project surfaces such as Toolbox-over-MCP.
# This is a DIFFERENT audience from the inference scope. A token minted for one
# is not valid for the other, and the resulting 401 does not say so clearly.
FOUNDRY_PROJECT_SCOPE = "https://ai.azure.com/.default"

# Azure Resource Manager, used only for control-plane preflight checks
# (listing deployments, reading quota). Never for inference.
ARM_SCOPE = "https://management.azure.com/.default"


class TokenProvider(Protocol):
    """A zero-argument callable returning a currently-valid bearer token."""

    def __call__(self) -> str: ...


@lru_cache(maxsize=1)
def get_credential() -> ChainedTokenCredential:
    """Build the workshop credential chain.

    ``AzureCliCredential`` is tried first on purpose. In a classroom the learner
    has just run ``az login``, and putting the CLI first makes the identity in
    use the identity they can inspect with ``az account show``. Falling through
    to ``DefaultAzureCredential`` keeps managed identity and environment
    credentials working for CI and hosted agents.
    """
    return ChainedTokenCredential(
        AzureCliCredential(),
        DefaultAzureCredential(exclude_interactive_browser_credential=True),
    )


def token_provider(scope: str = COGNITIVE_SERVICES_SCOPE) -> Callable[[], str]:
    """Return a refreshing bearer-token provider for ``scope``.

    Pass the returned callable to ``AnthropicFoundry(azure_ad_token_provider=...)``
    or to an Agent Framework client. Do not call it once and store the result.
    """
    return get_bearer_token_provider(get_credential(), scope)


def acquire_token(scope: str = COGNITIVE_SERVICES_SCOPE) -> str:
    """Acquire a single token. For preflight assertions only.

    Deliberately not used to configure clients - see the module docstring on
    token lifetime.
    """
    return get_credential().get_token(scope).token


def agent_sdk_env(*, set_process: bool = False) -> dict[str, str]:
    """Return the environment required by Claude Code / Agent SDK on Foundry.

    The Messages API labs use ``ANTHROPIC_FOUNDRY_BASE_URL`` plus a refreshing
    Azure token provider. Claude Code and the Agent SDK use the Claude Code
    runtime instead, which currently expects a static ``ANTHROPIC_AUTH_TOKEN``
    and the generic ``ANTHROPIC_BASE_URL``. That token expires in roughly one
    hour, so call this helper shortly before starting an SDK session.
    """
    from fsi_workshop.config import get_config

    _, cfg = get_config()
    opus = cfg.role("opus").deployment
    env = {
        "ANTHROPIC_BASE_URL": cfg.foundry.anthropic_base_url,
        "ANTHROPIC_AUTH_TOKEN": acquire_token(COGNITIVE_SERVICES_SCOPE),
        "ANTHROPIC_MODEL": opus,
        # Foundry tenant has no Haiku deployment in the reference setup. If the
        # Claude Code harness defaults to Haiku it fails during startup, so this
        # must name a deployment that exists.
        #
        # REJECTED: pointing this at claude-sonnet-5, which would be cheaper for
        # the harness's cheap background calls ($2/$10 against Opus $5/$25).
        # Sonnet is the tighter deployment at 20,000 TPM against Opus's 40,000,
        # and the Messages API labs already run there. Sending Agent SDK harness
        # traffic to Sonnet makes the two tracks contend for the same ceiling in
        # a room running both. Cost is traded for headroom deliberately. A
        # facilitator on a larger Sonnet quota should reconsider this line.
        "ANTHROPIC_SMALL_FAST_MODEL": opus,
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    }
    if set_process:
        os.environ.update(env)
    return env


def redact_token(token: str) -> str:
    """Render a token safely for a preflight report.

    Reports get pasted into chat and screen-shared during a workshop. A token is
    a bearer credential: possession is sufficient. Only ever show that one was
    obtained and roughly how large it was.
    """
    if not token:
        return "<none>"
    return f"<redacted: {len(token)} chars, starts {token[:4]}...>"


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
