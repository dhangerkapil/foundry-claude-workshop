"""Shared helpers for the T9 Claude and Foundry probes.

Each probe is small and additive: Entra ID only, tiny token budgets, workshop
names with the ``fsiws-`` prefix and ``purpose=fsi-workshop`` metadata, and no
deletion code. Endpoints come from the local, gitignored ``.env`` and
``config/models.yaml``; nothing environment-specific is written in this file.

Raw receipts, which carry real endpoints and request IDs, are written only to
the gitignored ``.artifacts/t9/`` folder. The sanitized, committed evidence
lives in ``docs/probes/2026-12-15-*.md``.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from fsi_workshop.auth import FOUNDRY_SCOPE, assert_no_key_credentials, get_credential  # noqa: E402
from fsi_workshop.config import get_config  # noqa: E402

ARTIFACTS = ROOT / ".artifacts" / "t9"
WORKSHOP_PREFIX = "fsiws-"
PURPOSE = {"purpose": "fsi-workshop"}
PROMPT_OK = "Reply with the single word OK."
REQUEST_ID_HEADERS = ("request-id", "x-request-id", "apim-request-id", "x-ms-request-id")


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def settings() -> Any:
    """Return the ``.env`` settings view, refusing API-key variables."""
    assert_no_key_credentials()
    return get_config()[0]


def models_config() -> Any:
    """Return the validated ``config/models.yaml`` view, refusing API-key variables."""
    assert_no_key_credentials()
    return get_config()[1]


def deployment(role: str) -> str:
    return models_config().role(role).deployment


def anthropic_base_url() -> str:
    return models_config().foundry.anthropic_base_url


def bearer(scope: str = FOUNDRY_SCOPE) -> str:
    """Mint a short-lived Entra token. Never print or persist the value."""
    return get_credential().get_token(scope).token


def write_receipt(probe: str, payload: dict[str, Any]) -> Path:
    """Write a new timestamped raw receipt; never overwrite an earlier one."""
    folder = ARTIFACTS / probe
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    path = folder / f"{stamp}.json"
    suffix = 1
    while path.exists():
        path = folder / f"{stamp}-{suffix}.json"
        suffix += 1
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    return path


def request_ids(headers: Any) -> dict[str, str]:
    return {name: headers[name] for name in REQUEST_ID_HEADERS if name in headers}


def post_messages(
    body: dict[str, Any],
    *,
    anthropic_version: str = "2026-10-21",
    beta: str | None = None,
    extra_headers: dict[str, str] | None = None,
    timeout: float = 120.0,
    attempts: int = 3,
) -> dict[str, Any]:
    """POST one Messages request over raw HTTPS and summarise the outcome.

    Raw HTTPS keeps the exact ``anthropic-version`` header and the service error
    text visible. HTTP 429 backs off and retries at most ``attempts`` times;
    any other status is returned as observed.
    """
    import httpx

    url = f"{anthropic_base_url()}/v1/messages"
    headers = {
        "Authorization": f"Bearer {bearer()}",
        "anthropic-version": anthropic_version,
        "content-type": "application/json",
    }
    if beta:
        headers["anthropic-beta"] = beta
    headers.update(extra_headers or {})
    outcome: dict[str, Any] = {}
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        response = httpx.post(url, headers=headers, json=body, timeout=timeout)
        outcome = summarise_response(response, elapsed=time.monotonic() - started)
        outcome["attempt"] = attempt
        if response.status_code != 429 or attempt == attempts:
            return outcome
        time.sleep(min(60.0, float(response.headers.get("retry-after", 10 * attempt))))
    return outcome


def summarise_response(response: Any, *, elapsed: float) -> dict[str, Any]:
    try:
        payload: Any = response.json()
    except ValueError:
        payload = response.text[:2000]
    result: dict[str, Any] = {
        "status": response.status_code,
        "elapsed_s": round(elapsed, 2),
        "request_ids": request_ids(response.headers),
    }
    if isinstance(payload, dict) and response.status_code < 400:
        result.update(
            model=payload.get("model"),
            stop_reason=payload.get("stop_reason"),
            content_types=[block.get("type") for block in payload.get("content", [])],
            text=" ".join(
                block.get("text", "") for block in payload.get("content", [])
                if block.get("type") == "text"
            )[:400],
            usage=payload.get("usage"),
            body=payload,
        )
    else:
        result["error"] = payload
    return result


def error_message(outcome: dict[str, Any]) -> str:
    """Return the service error message from a summarised failure, if any."""
    error = outcome.get("error")
    if isinstance(error, dict):
        inner = error.get("error", error)
        if isinstance(inner, dict):
            return str(inner.get("message") or inner)
        return str(inner)
    return str(error or "")


# --------------------------------------------------------------------------- Foundry project


def project_client() -> Any:
    """AIProjectClient on the workshop credential chain, with preview opt-in."""
    from azure.ai.projects import AIProjectClient

    from fsi_workshop.foundry_agents import project_endpoint

    return AIProjectClient(endpoint=project_endpoint(), credential=get_credential(),
                           allow_preview=True)


def account_arm_id() -> str:
    env, foundry = settings(), models_config().foundry
    if not (env.subscription_id and env.resource_group and foundry.resource):
        raise SystemExit("Set AZURE_SUBSCRIPTION_ID, AZURE_RESOURCE_GROUP and foundry.resource first.")
    return (f"/subscriptions/{env.subscription_id}/resourceGroups/{env.resource_group}"
            f"/providers/Microsoft.CognitiveServices/accounts/{foundry.resource}")


def project_arm_id() -> str:
    from fsi_workshop.foundry_agents import project_endpoint

    return f"{account_arm_id()}/projects/{project_endpoint().rsplit('/', 1)[-1]}"


def ensure_project_connection(name: str, properties: dict[str, Any], *,
                              api_version: str = "2026-11-01") -> dict[str, Any]:
    """Create an absent ``fsiws-`` project connection; never change an existing one."""
    import httpx

    from fsi_workshop.auth import ARM_SCOPE

    if not name.startswith(WORKSHOP_PREFIX):
        raise ValueError("Workshop connections must use the fsiws- prefix")
    url = f"https://management.azure.com{project_arm_id()}/connections/{name}"
    headers = {"Authorization": "Bearer " + get_credential().get_token(ARM_SCOPE).token}
    with httpx.Client(timeout=120, headers=headers) as arm:
        current = arm.get(url, params={"api-version": api_version})
        if current.status_code == 404:
            created = arm.put(url, params={"api-version": api_version},
                              json={"properties": properties})
            if created.status_code >= 400:
                raise RuntimeError(f"connection {name}: HTTP {created.status_code} {created.text[:600]}")
            action = "created"
        else:
            current.raise_for_status()
            existing = current.json()["properties"]
            for key in ("category", "target", "authType"):
                if str(existing.get(key)).lower() != str(properties.get(key)).lower():
                    raise RuntimeError(f"connection {name} exists with a different {key}; refusing to change it")
            action = "reused"
        readback = arm.get(url, params={"api-version": api_version})
        readback.raise_for_status()
    return {"action": action, "readback": readback.json()}


# Ceilings for every prompt-agent probe call. They are sent on each request,
# echoed back by the service in `response.created`, and kept in the receipt.
AGENT_MAX_OUTPUT_TOKENS = 256
AGENT_MAX_TOOL_CALLS = 4


def agent_request(prompt: str, *, max_output_tokens: int = AGENT_MAX_OUTPUT_TOKENS,
                  max_tool_calls: int = AGENT_MAX_TOOL_CALLS) -> dict[str, Any]:
    """Build the streamed Responses request for an agent-bound client, with ceilings."""
    if not 1 <= max_output_tokens <= 1024 or not 1 <= max_tool_calls <= 8:
        raise ValueError("Probe calls need a small output-token and tool-call ceiling")
    return {"input": prompt, "stream": True, "max_output_tokens": max_output_tokens,
            "max_tool_calls": max_tool_calls}


def invoke_agent(client: Any, agent_name: str, prompt: str, *, attempts: int = 3,
                 max_output_tokens: int = AGENT_MAX_OUTPUT_TOKENS,
                 max_tool_calls: int = AGENT_MAX_TOOL_CALLS) -> dict[str, Any]:
    """Invoke an agent once through its streamed Responses endpoint.

    Streaming keeps every completed output item (tool listing, tool calls and
    their results) even when the service ends the run with an error, so the
    receipt shows which step failed. A run stopped by a ceiling is reported as
    ``limit_reached`` rather than as an answer.
    """
    request = agent_request(prompt, max_output_tokens=max_output_tokens,
                            max_tool_calls=max_tool_calls)
    outcome: dict[str, Any] = {}
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        items: list[dict[str, Any]] = []
        final: dict[str, Any] = {}
        created: dict[str, Any] = {}
        try:
            with client.get_openai_client(agent_name=agent_name) as oai:
                stream = oai.with_options(max_retries=0, timeout=300).responses.create(**request)
                for event in stream:
                    data = event.model_dump(mode="json", warnings=False)
                    if data.get("type") == "response.created":
                        created = data.get("response") or {}
                    elif data.get("type") == "response.output_item.done":
                        items.append(data.get("item") or {})
                    elif data.get("type") in {"response.completed", "response.failed",
                                              "response.incomplete"}:
                        final = data.get("response") or {}
        except Exception as exc:  # noqa: BLE001 - only OpenAI client errors are handled
            outcome = _api_error(exc)
        else:
            reason = (final.get("incomplete_details") or {}).get("reason")
            outcome = {"status": final.get("status"), "model": final.get("model"),
                       "usage": final.get("usage"), "error": final.get("error"),
                       "incomplete_details": final.get("incomplete_details"),
                       "limit_reached": reason if final.get("status") == "incomplete" else None}
        outcome.update(
            attempt=attempt, elapsed_s=round(time.monotonic() - started, 2),
            limits={"max_output_tokens": max_output_tokens, "max_tool_calls": max_tool_calls},
            echoed_limits={key: created.get(key) for key in ("max_output_tokens", "max_tool_calls")},
            output_types=[item.get("type") for item in items],
            tool_steps=[_tool_step(item) for item in items if item.get("type") != "message"],
            output_text=" ".join(
                part.get("text", "") for item in items if item.get("type") == "message"
                for part in item.get("content") or [] if part.get("type") == "output_text"),
            items=items,
        )
        if outcome.get("http_status") == 429 and attempt < attempts:
            time.sleep(20 * attempt)
            continue
        return outcome
    return outcome


def _api_error(exc: Exception) -> dict[str, Any]:
    """Summarise an OpenAI client error; re-raise anything else."""
    import openai

    if isinstance(exc, openai.APIStatusError):
        return {"status": "http_error", "http_status": exc.status_code,
                "error": exc.body if exc.body is not None else str(exc),
                "request_ids": request_ids(exc.response.headers)}
    if isinstance(exc, openai.APIError):
        return {"status": "stream_error", "error": {"message": str(exc), "code": exc.code}}
    raise exc


def _tool_step(item: dict[str, Any]) -> dict[str, Any]:
    """Summarise one non-message output item for the console and the evidence."""
    output = item.get("output")
    return {key: value for key, value in {
        "type": item.get("type"), "name": item.get("name"), "status": item.get("status"),
        "arguments": item.get("arguments"),
        "output": output[:300] if isinstance(output, str) else output,
        "error": item.get("error"),
    }.items() if value not in (None, "", [])}
