"""Create the workshop's GPT judge deployment, additively and idempotently.

Foundry cloud evaluations, Agent Insights, red teaming and memory stores need an
Azure OpenAI GPT deployment; Claude can be the target but not the judge. This
script creates ``fsiws-gpt-judge`` on the configured Foundry account with the
smallest practical Global Standard capacity and ``purpose=fsi-workshop``. It
refuses to change an existing deployment of that name whose model differs, and
it never deletes anything.

Usage::

    python scripts/probes/p00_gpt_judge_deployment.py --model gpt-5.5 --version 2026-04-24
"""

from __future__ import annotations

import argparse
import time

import httpx
from _common import PURPOSE, models_config, settings, utc_now, write_receipt

from fsi_workshop.auth import ARM_SCOPE, get_credential

API_VERSION = "2025-06-01"
NAME = "fsiws-gpt-judge"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="gpt-5.5")
    parser.add_argument("--version", default="2026-04-24")
    parser.add_argument("--capacity", type=int, default=10,
                        help="Global Standard units; 1 unit = 1 request and 1,000 tokens per minute")
    args = parser.parse_args()

    env, foundry = settings(), models_config().foundry
    if not (env.subscription_id and env.resource_group and foundry.resource):
        raise SystemExit("Set AZURE_SUBSCRIPTION_ID, AZURE_RESOURCE_GROUP and foundry.resource first.")
    url = ("https://management.azure.com/subscriptions/" + env.subscription_id
           + "/resourceGroups/" + env.resource_group
           + "/providers/Microsoft.CognitiveServices/accounts/" + foundry.resource
           + "/deployments/" + NAME)
    desired = {"format": "OpenAI", "name": args.model, "version": args.version}
    body = {
        "sku": {"name": "GlobalStandard", "capacity": args.capacity},
        "properties": {"model": desired, "versionUpgradeOption": "NoAutoUpgrade"},
        "tags": PURPOSE,
    }
    headers = {"Authorization": "Bearer " + get_credential().get_token(ARM_SCOPE).token}
    receipt: dict = {"probe": "p00-gpt-judge", "at": utc_now(), "deployment": NAME, "requested": body}
    with httpx.Client(timeout=120, headers=headers) as arm:
        current = arm.get(url, params={"api-version": API_VERSION})
        if current.status_code == 200:
            model = current.json()["properties"]["model"]
            if {key: model.get(key) for key in desired} != desired:
                raise SystemExit(f"{NAME} exists with a different model; refusing to change it.")
            receipt["action"] = "reused"
        elif current.status_code == 404:
            created = arm.put(url, params={"api-version": API_VERSION}, json=body)
            receipt["create_status"] = created.status_code
            receipt["create_body"] = created.json() if created.content else None
            created.raise_for_status()
            receipt["action"] = "created"
        else:
            current.raise_for_status()
        for _ in range(60):
            state = arm.get(url, params={"api-version": API_VERSION}).json()
            if state["properties"].get("provisioningState") in {"Succeeded", "Failed"}:
                break
            time.sleep(10)
        receipt["readback"] = state
    path = write_receipt("p00-gpt-judge", receipt)
    print(NAME, receipt["action"], state["properties"].get("provisioningState"),
          state["properties"]["model"], state.get("tags"), state["sku"])
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
