"""Foundry client construction for Claude.

One place that knows how to build an authenticated ``AnthropicFoundry`` client,
so that no lab has to repeat the credential wiring - and so that the two ways to
get this subtly wrong are handled once:

1. **Both locators set.** ``AnthropicFoundry`` reads ``ANTHROPIC_FOUNDRY_RESOURCE``
   *and* ``ANTHROPIC_FOUNDRY_BASE_URL`` from the environment and raises
   ``ValueError: base_url and resource are mutually exclusive`` when both are
   present. A learner who filled in every line of ``.env`` hits this immediately,
   and the SDK error does not mention environment variables. We pass an explicit
   locator and never let the implicit env path fire.

2. **A key silently winning.** The constructor also reads
   ``ANTHROPIC_FOUNDRY_API_KEY``. If set, the client is key-authenticated even
   though we passed a token provider, and nothing appears wrong. We assert those
   variables are unset before constructing anything.

API version: anthropic 2.x sends ``anthropic-version: 2026-10-21`` by default,
and Foundry accepts it for Claude 5.5 (docs/probes/claude-foundry-2026-12-14.md).
If a resource ever rejects it, set ``foundry.anthropic_version: "2023-06-01"`` in
``config/models.yaml``; the clients then pin that header with
``default_headers``. Neither version accepts ``temperature``, ``top_p`` or
``top_k`` on the 5.x models, so the fallback does not bring sampling back.
"""

from __future__ import annotations

import os
from typing import Any, TypedDict

from anthropic import AnthropicFoundry, AsyncAnthropicFoundry

from fsi_workshop.auth import FOUNDRY_SCOPE, assert_no_key_credentials, token_provider
from fsi_workshop.config import FoundrySpec, ModelsConfig, ModelSpec, get_config
from fsi_workshop.validation_budget import validation_client_options

# Retries are handled by the SDK. The default of 2 is too low for a classroom
# where 20-40 learners share a 40 RPM deployment and 429s are expected rather
# than exceptional. Notebook 04 shows the 429 and this number is why it recovers.
DEFAULT_MAX_RETRIES = 5

# Validation runs (T101 / Kapil's decision C3) turn SDK retries off so a live
# notebook makes one attempt per request. Unset, the classroom default applies.
MAX_RETRIES_ENV = "FSI_WORKSHOP_MAX_RETRIES"


def default_max_retries() -> int:
    """``FSI_WORKSHOP_MAX_RETRIES`` when set to a non-negative integer, else 5."""
    value = os.environ.get(MAX_RETRIES_ENV, "").strip()
    if not value:
        return DEFAULT_MAX_RETRIES
    if not value.isdigit():
        raise ValueError(f"{MAX_RETRIES_ENV} must be a non-negative integer, got {value!r}")
    return int(value)

# Claude on Foundry can think for a long time on an adaptive-effort request.
# The SDK default would abort a legitimate long reasoning turn.
DEFAULT_TIMEOUT_SECONDS = 120.0


class _LocatorKwargs(TypedDict):
    base_url: str


def _locator_kwargs(foundry: FoundrySpec) -> _LocatorKwargs:
    """Always pass an explicit ``base_url`` (derived from the resource if needed).

    Passing ``resource=`` alone is not enough: the SDK then still reads an
    ambient ``ANTHROPIC_FOUNDRY_BASE_URL`` and raises ``base_url and resource are
    mutually exclusive`` (or, worse, sends traffic elsewhere). An explicit
    ``base_url`` argument wins over both environment variables.
    """
    return {"base_url": foundry.anthropic_base_url + "/"}


def _header_kwargs(foundry: FoundrySpec, kwargs: dict[str, Any]) -> dict[str, Any]:
    """Merge the optional ``anthropic-version`` pin into ``default_headers``."""
    headers = dict(kwargs.pop("default_headers", None) or {})
    if foundry.anthropic_version:
        headers.setdefault("anthropic-version", foundry.anthropic_version)
    return {"default_headers": headers} if headers else {}


def build_client(
    foundry: FoundrySpec | None = None,
    *,
    scope: str = FOUNDRY_SCOPE,
    max_retries: int | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    **kwargs: Any,
) -> AnthropicFoundry:
    """Build a synchronous Entra-authenticated Claude client for Foundry.

    Passes a *refreshing* ``azure_ad_token_provider`` for ``scope`` (default
    ``https://ai.azure.com/.default``). The provider is invoked on every request,
    so a notebook kernel left open past the one-hour token lifetime keeps
    working. ``foundry.anthropic_version`` in the config, when set, is sent as
    the ``anthropic-version`` header.
    """
    assert_no_key_credentials()
    spec = foundry or get_config()[1].foundry
    headers = _header_kwargs(spec, kwargs)
    if max_retries is None:
        max_retries = default_max_retries()
    max_retries = validation_client_options(max_retries, kwargs)
    return AnthropicFoundry(
        azure_ad_token_provider=token_provider(scope),
        max_retries=max_retries,
        timeout=timeout,
        **_locator_kwargs(spec),
        **headers,
        **kwargs,
    )


def build_async_client(
    foundry: FoundrySpec | None = None,
    *,
    scope: str = FOUNDRY_SCOPE,
    max_retries: int | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    **kwargs: Any,
) -> AsyncAnthropicFoundry:
    """Async counterpart of :func:`build_client`."""
    assert_no_key_credentials()
    spec = foundry or get_config()[1].foundry
    headers = _header_kwargs(spec, kwargs)
    if max_retries is None:
        max_retries = default_max_retries()
    max_retries = validation_client_options(max_retries, kwargs)
    return AsyncAnthropicFoundry(
        azure_ad_token_provider=token_provider(scope),
        max_retries=max_retries,
        timeout=timeout,
        **_locator_kwargs(spec),
        **headers,
        **kwargs,
    )


def workshop_client(role: str = "sonnet") -> tuple[AnthropicFoundry, ModelSpec, ModelsConfig]:
    """One-line lab setup: client, resolved model spec, and full config.

    Labs call this so the first cell is about Claude, not about plumbing::

        client, model, cfg = workshop_client("sonnet")
        msg = client.messages.create(
            model=model.deployment, max_tokens=512, messages=[...]
        )

    Note ``model.deployment`` - labs always send the *deployment name*, which is
    resolved from a role in ``config/models.yaml``. No lab hardcodes a model ID
    and none uses a "latest" alias.
    """
    _settings, cfg = get_config()
    spec = cfg.role(role)
    return build_client(cfg.foundry), spec, cfg


def supports_hosted_on_anthropic_only(cfg: ModelsConfig) -> bool:
    """Whether Anthropic-hosted-only features can work on this resource.

    Code execution, the Files API, the Agent Skills API, and programmatic tool
    calling are Hosted-on-Anthropic features. On a Hosted-on-Azure deployment
    they return ``400`` by design - that is not a bug and not a quota problem.
    Labs branch on this so the negative test is framed as expected behaviour.
    """
    return not cfg.foundry.hosted_on_azure
