"""Probe 14: Microsoft Copilot SDK BYOK against Foundry's ``/anthropic`` endpoint.

The Copilot SDK's BYOK ``anthropic`` provider is documented for the Anthropic
API. This probe points it at the Foundry Claude endpoint
(``https://<resource>.services.ai.azure.com/anthropic``) with Entra ID only: the
``bearer_token_provider`` callback mints a short-lived token for the Foundry
audience, Copilot API inference is disabled, and the session runs in ``empty``
mode with no tools, so nothing can run on the machine.

Run it in an environment with ``microsoft-copilot-sdk`` and its runtime
(``python -m copilot download-runtime``)::

    python scripts/probes/p14_copilot_sdk_byok.py
"""

from __future__ import annotations

import argparse
import asyncio
from importlib import metadata
from typing import Any

from _common import (
    ARTIFACTS,
    anthropic_base_url,
    bearer,
    deployment,
    models_config,
    utc_now,
    write_receipt,
)

PROMPT = "Reply with the single word OK."


async def run(model: str, timeout: float, canonical: str = "") -> dict[str, Any]:
    from copilot import CopilotClient, RuntimeConnection
    from copilot.rpc import PermissionDecisionReject

    token_requests: list[str] = []

    def token(args: Any) -> str:
        token_requests.append(str(args.get("provider_name")))
        return bearer()

    def deny(request: Any, invocation: Any) -> Any:
        return PermissionDecisionReject(feedback="Probe sessions have no tools.")

    events: list[dict[str, Any]] = []
    done = asyncio.Event()
    base = ARTIFACTS / "copilot-base"
    base.mkdir(parents=True, exist_ok=True)
    client = CopilotClient(mode="empty",
                           runtime=RuntimeConnection.for_spawned_stdio(base_directory=str(base)))
    await client.start()
    try:
        inference: dict[str, Any] = {"default_provider": "foundry", "providers": [{
            "name": "foundry", "type": "anthropic", "base_url": anthropic_base_url(),
            "bearer_token_provider": token,
        }]}
        if canonical:
            # Declare the deployment as a known Claude model so the runtime applies
            # that model's request behavior; the wire model stays the deployment name.
            inference["models"] = [{"id": model, "provider": "foundry", "model_id": canonical,
                                    "wire_model": model, "max_output_tokens": 256}]
        session = await client.create_session(
            model=f"foundry/{model}" if canonical else model,
            github={"capi": {"enabled": False}},
            tools={"available_tools": []},
            permissions={"on_request": deny},
            inference=inference,
        )

        def on_event(event: Any) -> None:
            kind = getattr(getattr(event, "type", None), "value", str(getattr(event, "type", "")))
            data = getattr(event, "data", None)
            events.append({"type": kind, "data": str(data)[:1500]})
            if kind in {"session.idle", "session.error"}:
                done.set()

        session.on(on_event)
        await session.send(PROMPT)
        try:
            await asyncio.wait_for(done.wait(), timeout=timeout)
            timed_out = False
        except TimeoutError:
            timed_out = True
        await session.disconnect()
    finally:
        await client.stop()
    replies = [e["data"] for e in events if e["type"] == "assistant.message"]
    errors = [e for e in events if "error" in e["type"]]
    return {"model": model, "canonical_model_id": canonical, "token_requests": token_requests,
            "timed_out": timed_out, "replies": replies, "errors": errors, "events": events}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", default="small")
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--canonical", action="store_true",
                        help="declare the deployment's canonical Claude model id to the runtime")
    args = parser.parse_args()
    receipt: dict[str, Any] = {"probe": "p14-copilot-sdk-byok", "at": utc_now(),
                               "sdk_version": metadata.version("microsoft-copilot-sdk")}
    canonical = models_config().role(args.role).model_id if args.canonical else ""
    try:
        receipt.update(asyncio.run(run(deployment(args.role), args.timeout, canonical)))
    except Exception as exc:  # noqa: BLE001 - the failure is the evidence
        receipt["exception"] = {"type": type(exc).__name__, "detail": str(exc)[:4000]}
    path = write_receipt("p14-copilot-sdk-byok", receipt)
    print("sdk:", receipt["sdk_version"], "token requests:", receipt.get("token_requests"))
    print("replies:", receipt.get("replies"), "timed out:", receipt.get("timed_out"))
    for error in receipt.get("errors", []):
        print("error event:", error)
    if "exception" in receipt:
        print("exception:", receipt["exception"])
    print("event types:", [e["type"] for e in receipt.get("events", [])])
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
