"""Create dedicated Search and Content Understanding resources additively.

Entra-only. Never updates an existing resource or performs cleanup. Receipts are
private files under .artifacts; the facilitator records them in the inventory.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from azure.identity import AzureCliCredential, get_bearer_token_provider

from fsi_workshop.knowledge_iq_live import cu_completion_model, require_cu_model_support


def workshop_service_name(value: str) -> str:
    """Restrict names used in both ARM paths and cognitive service origins."""
    if not re.fullmatch(r"fsiws-[a-z0-9](?:[a-z0-9-]{0,52}[a-z0-9])?", value) or "--" in value:
        raise ValueError(
            "Use a 7-60 character lowercase fsiws- service name with only letters, "
            "digits and single hyphens, ending in a letter or digit"
        )
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subscription", required=True)
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--resource-group", required=True)
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--search-name", required=True, type=workshop_service_name)
    parser.add_argument("--content-name", required=True, type=workshop_service_name)
    parser.add_argument("--only", choices=["search", "content", "both"], default="both")
    parser.add_argument("--deploy-content-models", action="store_true",
                        help="Create dedicated GPT 5.5+ and embedding deployments only if CU advertises support")
    parser.add_argument("--cu-chat-model", default="gpt-5.5", type=cu_completion_model)
    parser.add_argument("--cu-chat-deployment", default="fsiws-cu-gpt55")
    parser.add_argument("--cu-chat-version", help="Exact version verified in the regional model catalog; required with --deploy-content-models")
    parser.add_argument("--cu-chat-capacity", type=int, default=1)
    args = parser.parse_args()
    if args.deploy_content_models:
        if args.only == "search":
            parser.error("--deploy-content-models requires --only content or both")
        if not args.cu_chat_version or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", args.cu_chat_version):
            parser.error("Pass --cu-chat-version from the actual regional model catalog; no version is assumed")
        if not re.fullmatch(r"fsiws-[a-z0-9][a-z0-9-]{1,80}", args.cu_chat_deployment):
            parser.error("--cu-chat-deployment must be a workshop-prefixed deployment name")
        if args.cu_chat_capacity < 1:
            parser.error("--cu-chat-capacity must be positive")
    task_root = Path(__file__).resolve().parents[1]
    bus = Path(os.environ.get("LOCALAPPDATA", "")) / "AgentBus" / "bin" / "agentbus.cmd"
    if bus.exists():
        enabled = subprocess.run([str(bus), "is-enabled", str(task_root)], check=False, capture_output=True)  # noqa: S603 - fixed installed CLI, explicit repo
        if enabled.returncode == 1:
            return 1
    credential = AzureCliCredential(tenant_id=args.tenant, process_timeout=180)
    scope = "https://management.azure.com/.default"
    token_provider = get_bearer_token_provider(credential, scope)
    base = f"https://management.azure.com/subscriptions/{args.subscription}"
    group = f"{base}/resourceGroups/{args.resource_group}"
    out = Path(__file__).resolve().parents[1] / ".artifacts" / "knowledge-iq"
    out.mkdir(parents=True, exist_ok=True)
    receipts = []

    def request(method, url, **kwargs):
        if urlsplit(url).hostname != "management.azure.com":
            raise ValueError("Unexpected ARM polling host")
        headers = {"Authorization": "Bearer " + token_provider()}
        response = httpx.request(method, url, headers=headers, timeout=120, **kwargs)
        print(f"ARM {method}: HTTP {response.status_code}", flush=True)
        if response.status_code >= 400 and response.status_code != 404:
            (out / "last-arm-error.json").write_text(response.text, encoding="utf-8")
        return response

    resources = [
        ("search", args.search_name, "Microsoft.Search/searchServices", "2025-05-01", {
            "location": args.location, "sku": {"name": "basic"},
            "tags": {"purpose": "fsi-workshop", "task": "knowledge-iq"},
            "identity": {"type": "SystemAssigned"},
            "properties": {"replicaCount": 1, "partitionCount": 1,
                           "hostingMode": "default", "disableLocalAuth": True,
                           "semanticSearch": "free"},
        }),
        ("content", args.content_name, "Microsoft.CognitiveServices/accounts", "2025-06-01", {
            "location": args.location, "kind": "AIServices", "sku": {"name": "S0"},
            "tags": {"purpose": "fsi-workshop", "task": "knowledge-iq"},
            "identity": {"type": "SystemAssigned"},
            "properties": {"customSubDomainName": args.content_name,
                           "disableLocalAuth": True, "publicNetworkAccess": "Enabled"},
        }),
    ]
    for label, name, provider, version, body in resources:
        if args.only != "both" and args.only != label:
            continue
        url = f"{group}/providers/{provider}/{name}?api-version={version}"
        response = request("GET", url)
        if response.status_code == 200:
            existing = response.json()
            if existing.get("tags", {}).get("purpose") != "fsi-workshop":
                raise RuntimeError("Refusing to reuse a resource without the workshop tag")
            print(f"{label}: existing workshop resource, left unchanged", flush=True)
        elif response.status_code == 404:
            response = request("PUT", url, json=body)
            (out / f"{label}-create.json").write_text(response.text, encoding="utf-8")
            response.raise_for_status()
            print(f"{label}: create accepted ({response.status_code})", flush=True)
        else:
            response.raise_for_status()
        deadline = time.monotonic() + 900
        while time.monotonic() < deadline:
            response = request("GET", url)
            response.raise_for_status()
            resource = response.json()
            state = resource.get("properties", {}).get("provisioningState", "")
            (out / f"{label}-latest.json").write_text(json.dumps(resource, indent=2), encoding="utf-8")
            print(f"{label}: state={state}", flush=True)
            if state.lower() == "succeeded":
                break
            if state.lower() in {"failed", "canceled"}:
                raise RuntimeError(f"{label} provisioning {state}")
            time.sleep(10)
        else:
            raise TimeoutError(f"{label} provisioning still pending; inspect the receipt")
        (out / f"{label}-resource.json").write_text(json.dumps(resource, indent=2), encoding="utf-8")
        receipts.append({"kind": label, "id": resource["id"], "state": state})
        print(f"{label}: {state}; Entra-only resource receipt saved", flush=True)
        # Decode only the oid claim to scope new role assignments. No token is saved.
        import base64

        encoded = token_provider().split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
        principal = claims["oid"]
        principal_type = "ServicePrincipal" if claims.get("idtyp") == "app" else "User"
        roles = ({"Search Service Contributor": "7ca78c08-252a-4471-8644-bb5ff32d4ba0",
                  "Search Index Data Contributor": "8ebe5a00-799e-43f5-93ac-243d3dce84a7"}
                 if label == "search" else {"Cognitive Services User": "a97b65f3-24c7-4388-baec-2e87135dc908"})
        for role, role_id in roles.items():
            assignment = str(uuid.uuid5(uuid.NAMESPACE_URL, resource["id"] + principal + role_id))
            role_url = f"https://management.azure.com{resource['id']}/providers/Microsoft.Authorization/roleAssignments/{assignment}?api-version=2022-04-01"
            existing = request("GET", role_url)
            if existing.status_code == 404:
                granted = request("PUT", role_url, json={"properties": {
                    "roleDefinitionId": f"/subscriptions/{args.subscription}/providers/Microsoft.Authorization/roleDefinitions/{role_id}",
                    "principalId": principal, "principalType": principal_type}})
                (out / f"{label}-{role_id}-role.json").write_text(granted.text, encoding="utf-8")
                granted.raise_for_status()
            else:
                existing.raise_for_status()
            print(f"{label}: {role} assignment recorded", flush=True)
        if label == "content" and args.deploy_content_models:
            cognitive_token = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")
            prebuilt = httpx.get(
                f"https://{args.content_name}.cognitiveservices.azure.com/contentunderstanding/analyzers/prebuilt-document?api-version=2025-11-01",
                headers={"Authorization": "Bearer " + cognitive_token()}, timeout=90,
            )
            prebuilt.raise_for_status()
            supported = prebuilt.json().get("supportedModels", {})
            require_cu_model_support(supported, args.cu_chat_model)
            deployments = [(args.cu_chat_deployment, args.cu_chat_model, args.cu_chat_version, args.cu_chat_capacity),
                           ("fsiws-cu-embedding", "text-embedding-3-large", "1", 1)]
            for deployment, model, model_version, capacity in deployments:
                deployment_url = f"https://management.azure.com{resource['id']}/deployments/{deployment}?api-version=2025-06-01"
                result = request("GET", deployment_url)
                if result.status_code == 404:
                    result = request("PUT", deployment_url, json={
                        "sku": {"name": "GlobalStandard", "capacity": capacity},
                        "tags": {"purpose": "fsi-workshop"},
                        "properties": {"model": {"format": "OpenAI", "name": model, "version": model_version},
                                       "versionUpgradeOption": "NoAutoUpgrade"}})
                result.raise_for_status()
                (out / f"{deployment}.json").write_text(result.text, encoding="utf-8")
                for _ in range(90):
                    ready = request("GET", deployment_url)
                    ready.raise_for_status()
                    if ready.json().get("properties", {}).get("provisioningState", "").lower() == "succeeded":
                        break
                    time.sleep(5)
                else:
                    raise TimeoutError("CU model is not ready; inspect the deployment receipt")
                actual = ready.json().get("properties", {}).get("model", {})
                if actual.get("name") != model or actual.get("version") != model_version:
                    raise ValueError("Existing dedicated model differs from requested pin; use another name")
                print(f"content: dedicated {model} deployment ready", flush=True)
            defaults_url = f"https://{args.content_name}.cognitiveservices.azure.com/contentunderstanding/defaults?api-version=2025-11-01"
            defaults_headers = {"Authorization": "Bearer " + cognitive_token()}
            defaults = httpx.get(defaults_url, headers=defaults_headers, timeout=90)
            unset = defaults.status_code == 400 and defaults.json().get("error", {}).get("innererror", {}).get("code") == "DefaultsNotSet"
            if not unset:
                defaults.raise_for_status()
            mappings = {} if unset else defaults.json().get("modelDeployments", {})
            expected = {args.cu_chat_model: args.cu_chat_deployment, "text-embedding-3-large": "fsiws-cu-embedding"}
            if not mappings:
                configured = httpx.patch(defaults_url, json={"modelDeployments": expected},
                                         headers={**defaults_headers, "Content-Type": "application/merge-patch+json"}, timeout=90)
                (out / "content-defaults.json").write_text(configured.text, encoding="utf-8")
                configured.raise_for_status()
            elif any(mappings.get(key) != value for key, value in expected.items()):
                raise ValueError("Existing CU defaults differ; refusing to replace them")
            print("content: initial CU defaults configured or verified", flush=True)
    (out / "provisioning.json").write_text(json.dumps(receipts, indent=2), encoding="utf-8")
    print("Record both resources, RBAC assignments and ongoing Search charges in cleanup.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
