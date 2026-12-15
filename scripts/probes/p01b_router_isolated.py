"""Probe 1b: the model router Messages API with an eligible Claude deployment.

Model router answers Messages requests only with Claude deployments of the
Anthropic-hosted version (``1``) on Global Standard in the same Foundry
resource. Adding such a deployment to a shared account would change what that
account's existing router deployment and Auto can route to, so this probe uses
a new, isolated ``fsiws-`` AIServices account (Entra only, ``purpose=fsi-workshop``)
with one Claude Haiku 5.5 version-1 deployment and one model router deployment,
then sends one tiny request under each ``anthropic-version``.

Creates resources only when absent; never changes or deletes anything.

Usage::

    python scripts/probes/p01b_router_isolated.py --account fsiws-router-<unique-suffix>
"""

from __future__ import annotations

import argparse
import time
from typing import Any

import httpx
from _common import PROMPT_OK, PURPOSE, bearer, settings, summarise_response, utc_now, write_receipt

from fsi_workshop.auth import ARM_SCOPE, get_credential

API = "2025-06-01"
VERSIONS = ("2023-06-01", "2026-10-21")


def put_if_absent(arm: httpx.Client, url: str, body: dict[str, Any]) -> dict[str, Any]:
    current = arm.get(url, params={"api-version": API})
    if current.status_code == 200:
        return {"action": "reused", "state": current.json()}
    if current.status_code != 404:
        current.raise_for_status()
    created = arm.put(url, params={"api-version": API}, json=body)
    if created.status_code >= 400:
        return {"action": "failed", "status": created.status_code, "detail": created.text[:2000]}
    for _ in range(90):
        state = arm.get(url, params={"api-version": API}).json()
        if state.get("properties", {}).get("provisioningState") in {"Succeeded", "Failed"}:
            return {"action": "created", "state": state}
        time.sleep(10)
    return {"action": "created", "state": state}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--account", required=True, help="new fsiws- account name (also its subdomain)")
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--claude-capacity", type=int, default=10)
    parser.add_argument("--router-capacity", type=int, default=10)
    args = parser.parse_args()
    if not args.account.startswith("fsiws-"):
        raise SystemExit("The isolated account must use the fsiws- prefix.")

    env = settings()
    account_id = (f"/subscriptions/{env.subscription_id}/resourceGroups/{env.resource_group}"
                  f"/providers/Microsoft.CognitiveServices/accounts/{args.account}")
    base = "https://management.azure.com" + account_id
    receipt: dict[str, Any] = {"probe": "p01b-router-isolated", "at": utc_now(), "steps": {}}
    headers = {"Authorization": "Bearer " + get_credential().get_token(ARM_SCOPE).token}
    with httpx.Client(timeout=180, headers=headers) as arm:
        receipt["steps"]["account"] = account = put_if_absent(arm, base, {
            "kind": "AIServices", "sku": {"name": "S0"}, "location": args.location, "tags": PURPOSE,
            "identity": {"type": "SystemAssigned"},
            "properties": {"customSubDomainName": args.account, "disableLocalAuth": True,
                           "publicNetworkAccess": "Enabled"},
        })
        props = account.get("state", {}).get("properties", {})
        receipt["account_properties"] = {k: props.get(k) for k in (
            "provisioningState", "publicNetworkAccess", "disableLocalAuth", "endpoint")}
        if props.get("provisioningState") != "Succeeded":
            path = write_receipt("p01b-router-isolated", receipt)
            print("account not ready:", receipt["account_properties"], account.get("detail"), path)
            return 1
        deployments = {
            "fsiws-claude-haiku-5-5-v1": {"sku": {"name": "GlobalStandard", "capacity": args.claude_capacity},
                                          "properties": {"model": {"format": "Anthropic", "name": "claude-haiku-5-5",
                                                                   "version": "1"}}},
            "fsiws-model-router": {"sku": {"name": "GlobalStandard", "capacity": args.router_capacity},
                                   "properties": {"model": {"format": "OpenAI", "name": "model-router",
                                                            "version": "2025-11-18"}}},
        }
        for name, body in deployments.items():
            result = put_if_absent(arm, f"{base}/deployments/{name}", {**body, "tags": PURPOSE})
            state = result.get("state", {})
            receipt["steps"][name] = {"action": result["action"], "status": result.get("status"),
                                      "detail": result.get("detail"),
                                      "provisioningState": state.get("properties", {}).get("provisioningState"),
                                      "model": state.get("properties", {}).get("model")}
    endpoint = f"https://{args.account}.services.ai.azure.com/anthropic/v1/messages"
    calls = []
    for model in ("fsiws-model-router", "fsiws-claude-haiku-5-5-v1"):
        for version in VERSIONS:
            started = time.monotonic()
            response = httpx.post(endpoint, timeout=120, json={
                "model": model, "max_tokens": 32,
                "messages": [{"role": "user", "content": PROMPT_OK}],
            }, headers={"Authorization": f"Bearer {bearer()}", "anthropic-version": version,
                        "content-type": "application/json"})
            outcome = summarise_response(response, elapsed=time.monotonic() - started)
            outcome.pop("body", None)
            calls.append({"model_requested": model, "anthropic_version": version, **outcome})
            print(f"{model:>28} {version}: HTTP {outcome['status']} -> "
                  f"{outcome.get('model') or outcome.get('error')} {outcome.get('text', '')!r}")
    receipt["calls"] = calls
    path = write_receipt("p01b-router-isolated", receipt)
    for key, step in receipt["steps"].items():
        print(key, {k: v for k, v in step.items() if k != "state"} if key != "account" else step["action"])
    print("account:", receipt["account_properties"])
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
