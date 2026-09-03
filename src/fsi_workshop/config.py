"""Typed configuration for the workshop.

Two inputs, one merged view:

* ``.env``            - environment/tenant wiring, secrets-free (Entra only).
* ``config/models.yaml`` - the model contract: role -> deployment name, plus the
  capacity and capability facts a lab needs in order to fail loudly and early.

The split exists because the two change for different reasons. ``.env`` changes
per learner; ``models.yaml`` changes per Foundry resource and is the thing an
instructor edits once for a cohort.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, model_validator

# Credential variables that MUST NOT carry a value in this workshop.
#
# The Anthropic SDK resolves Foundry credentials in this order:
#     ANTHROPIC_FOUNDRY_AUTH_TOKEN > ANTHROPIC_FOUNDRY_API_KEY > Azure credential chain
#
# A stray value in either therefore silently *wins* over the Entra path. The
# request still succeeds, so nothing looks broken - the learner just never
# exercises keyless auth and carries a key habit back to their bank. Preflight
# treats a non-empty value here as a hard failure.
FORBIDDEN_CREDENTIAL_VARS = (
    "ANTHROPIC_FOUNDRY_AUTH_TOKEN",
    "ANTHROPIC_FOUNDRY_API_KEY",
)

ModelRole = Literal["opus", "sonnet", "small", "embedding"]


def repo_root() -> Path:
    """Return the repository root, resolved from this file's location."""
    return Path(__file__).resolve().parents[2]


class ModelSpec(BaseModel):
    """One model role bound to a concrete Foundry deployment."""

    deployment: str
    model_id: str = ""
    model_version: str = ""
    provider: Literal["anthropic", "openai"] = "anthropic"

    rpm: int | None = None
    tpm: int | None = None  # Claude ITPM; the deployment API calls this key "token".
    dimensions: int | None = None

    input_cost_per_mtok: float = 0.0
    output_cost_per_mtok: float = 0.0
    # Prompt caching is billed at three different rates. Modelling them
    # separately is what makes the caching lab's savings claim measurable: a cache
    # write costs MORE than a plain input token, so a cache that never gets read
    # is a net loss, not a wash.
    cache_write_cost_per_mtok: float = 0.0
    cache_read_cost_per_mtok: float = 0.0

    cache_min_tokens: int | None = None
    thinking_modes: list[str] = Field(default_factory=list)
    rejects_sampling: list[str] = Field(default_factory=list)

    is_downgraded: bool = False
    downgrade_note: str = ""

    def supports_thinking(self, mode: str) -> bool:
        return mode in self.thinking_modes

    def rejects(self, parameter: str) -> bool:
        return parameter in self.rejects_sampling


class FoundrySpec(BaseModel):
    resource: str = ""
    base_url: str = ""
    project_endpoint: str = ""
    region: str = ""
    hosting_version: Literal["azure", "anthropic"] = "azure"

    @model_validator(mode="after")
    def _need_one_locator(self) -> FoundrySpec:
        if not self.resource and not self.base_url:
            raise ValueError(
                "config/models.yaml must set foundry.resource or foundry.base_url"
            )
        return self

    @property
    def anthropic_base_url(self) -> str:
        if self.base_url:
            return self.base_url.rstrip("/")
        return f"https://{self.resource}.services.ai.azure.com/anthropic"

    @property
    def hosted_on_azure(self) -> bool:
        return self.hosting_version == "azure"


class CapacitySpec(BaseModel):
    """Peak-load assumptions; token average means uncached input tokens."""

    avg_tokens_per_request: int = 2500
    synchronised_fraction: float = 0.8
    max_pool_utilisation: float = 0.75


class ModelsConfig(BaseModel):
    schema_version: int = 1
    foundry: FoundrySpec
    models: dict[str, ModelSpec]
    capacity: CapacitySpec = Field(default_factory=CapacitySpec)

    def role(self, name: ModelRole | str) -> ModelSpec:
        try:
            return self.models[name]
        except KeyError as exc:
            available = ", ".join(sorted(self.models)) or "<none>"
            raise KeyError(
                f"Model role {name!r} is not defined in config/models.yaml. "
                f"Defined roles: {available}."
            ) from exc


class Settings(BaseModel):
    """Environment wiring. Values come from ``.env`` / process environment."""

    subscription_id: str = ""
    resource_group: str = ""
    tenant_id: str = ""

    project_endpoint: str = ""
    embedding_deployment: str = ""
    azure_openai_endpoint: str = ""

    search_endpoint: str = ""
    search_index: str = ""

    app_insights_connection_string: str = ""
    content_recording_enabled: bool = False

    max_usd_per_run: float = 0.50
    env_name: str = "local"

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            subscription_id=os.getenv("AZURE_SUBSCRIPTION_ID", ""),
            resource_group=os.getenv("AZURE_RESOURCE_GROUP", ""),
            tenant_id=os.getenv("AZURE_TENANT_ID", ""),
            project_endpoint=os.getenv("FOUNDRY_PROJECT_ENDPOINT", ""),
            embedding_deployment=os.getenv("EMBEDDING_MODEL_DEPLOYMENT_NAME", ""),
            azure_openai_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", ""),
            search_endpoint=os.getenv("AZURE_AI_SEARCH_ENDPOINT", ""),
            search_index=os.getenv("AZURE_SEARCH_INDEX_NAME", ""),
            app_insights_connection_string=os.getenv(
                "APPLICATIONINSIGHTS_CONNECTION_STRING", ""
            ),
            content_recording_enabled=_as_bool(
                os.getenv("AZURE_TRACING_GEN_AI_CONTENT_RECORDING_ENABLED")
            ),
            max_usd_per_run=float(os.getenv("WORKSHOP_MAX_USD_PER_RUN", "0.50")),
            env_name=os.getenv("WORKSHOP_ENV_NAME", "local"),
        )


def _as_bool(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def leaked_credential_vars() -> list[str]:
    """Return forbidden credential variables that currently hold a value.

    Checked by preflight and by a unit test. An empty list is the required state.
    """
    return [name for name in FORBIDDEN_CREDENTIAL_VARS if os.getenv(name, "").strip()]


def models_config_path() -> Path:
    override = os.getenv("FSI_WORKSHOP_MODELS_CONFIG")
    if override:
        return Path(override)
    return repo_root() / "config" / "models.yaml"


def load_env(dotenv_path: Path | None = None) -> None:
    """Load ``.env`` without overriding variables already set in the process.

    ``override=False`` matters: CI and hosted-agent runtimes inject real values
    as process environment, and a stale committed-adjacent ``.env`` must never
    win over them.
    """
    path = dotenv_path or (repo_root() / ".env")
    if path.exists():
        load_dotenv(path, override=False)


def load_models_config(path: Path | None = None) -> ModelsConfig:
    target = path or models_config_path()
    if not target.exists():
        raise FileNotFoundError(
            f"{target} not found. Copy config/models.example.yaml to "
            f"config/models.yaml and edit it, then rerun "
            f"`python -m fsi_workshop.cli validate-config`."
        )
    raw: dict[str, Any] = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
    return ModelsConfig.model_validate(raw)


@lru_cache(maxsize=1)
def get_config() -> tuple[Settings, ModelsConfig]:
    """Load and cache ``.env`` + ``models.yaml`` as one view."""
    load_env()
    return Settings.from_env(), load_models_config()
