"""Read-only readiness assessment. All service traffic crosses AuditClient.read.

Responses stay in memory. Exports contain authored findings and counts, never
response bodies. A closed registry, rather than a caller-supplied URL, selects
each request. The sole inference operation requires explicit smoke consent.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeGuard
from urllib.parse import parse_qsl, urlsplit

ARM = "https://management.azure.com"
ARM_SCOPE = ARM + "/.default"
AI_SCOPE = "https://ai.azure.com/.default"
FOUNDRY_USER = "53ca6127-db72-4b80-b1b0-d745d6d5456d"
STATUSES = ("PASS", "WARN", "FAIL", "MANUAL", "SKIP", "ERROR")
MAX_AGENT_INVENTORY = 200
CHECK_TITLES = {
    "RA-F01": "Foundry account and project",
    "RA-F02": "Claude regional availability",
    "RA-F03": "Claude 5.5 deployment tiers",
    "RA-F04": "Deployment hosting versions",
    "RA-F05": "Deployment SKU and residency",
    "RA-F06": "Claude quota headroom",
    "RA-F07": "Subscription eligibility and Marketplace terms",
    "RA-F08": "Soft-deleted accounts holding quota",
    "RA-I01": "Entra-only authentication",
    "RA-I02": "Human inference RBAC",
    "RA-I03": "Hosted runtime inference RBAC",
    "RA-I04": "Agent identity inventory and sponsors",
    "RA-N01": "Public access and private endpoints",
    "RA-N02": "Outbound access and network injection",
    "RA-N03": "Hosted-agent egress policy references",
    "RA-S01": "Content-safety coverage for Claude",
    "RA-G01": "Approved-model policies",
    "RA-G02": "Baseline policy compliance",
    "RA-G03": "Tool and agent-kind policies",
    "RA-G04": "AI gateway token limits and direct-path closure",
    "RA-G05": "Cost allocation tags",
    "RA-O01": "Application Insights connection",
    "RA-O02": "Recent gen_ai spans",
    "RA-O03": "Diagnostic settings",
    "RA-O04": "Monitoring alerts",
    "RA-R01": "Search service posture",
    "RA-R02": "Search permission filters",
    "RA-K01": "Key Vault posture",
    "RA-C01": "Budget alerts",
    "RA-T01": "Defender for AI",
    "RA-T02": "SIEM connectors",
    "RA-E01": "Evaluation and red-team evidence",
}


@dataclass(frozen=True)
class Target:
    subscription: str
    resource_group: str
    account: str
    project: str
    tenant: str = ""
    principal_id: str = ""
    search: str = ""
    search_index: str = ""
    vault: str = ""
    workspace: str = ""
    workspace_id: str = ""

    def __post_init__(self) -> None:
        for key in ("subscription", "tenant", "principal_id", "workspace_id"):
            value = getattr(self, key)
            if value and not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", value):
                raise ValueError(f"{key} must be a UUID")
        for key in ("resource_group", "account", "project", "search", "search_index",
                    "vault", "workspace"):
            value = getattr(self, key)
            if value and not re.fullmatch(r"[a-zA-Z0-9_().-]{1,90}", value):
                raise ValueError(f"{key} must be a resource name, not a URL or path")
        if not all((self.subscription, self.resource_group, self.account, self.project)):
            raise ValueError("subscription, resource_group, account and project are required")
        for key in ("account", "search", "vault"):
            if getattr(self, key) and not re.fullmatch(r"[a-zA-Z0-9-]+", getattr(self, key)):
                raise ValueError(f"{key} must be a DNS label")

    @property
    def group_path(self) -> str:
        return f"/subscriptions/{self.subscription}/resourceGroups/{self.resource_group}"

    @property
    def account_path(self) -> str:
        return self.group_path + f"/providers/Microsoft.CognitiveServices/accounts/{self.account}"


@dataclass(frozen=True)
class Operation:
    method: str
    url: str
    scope: str
    permission: str
    payload: dict[str, Any] | None = None
    inference: bool = False


def operations(target: Target, region: str = "") -> dict[str, Operation]:
    """Exact endpoints only. No key retrieval, document reads or mutations."""
    sub = f"/subscriptions/{target.subscription}"
    account = target.account_path
    group = target.group_path
    project = account + f"/projects/{target.project}"
    result: dict[str, Operation] = {}

    def arm(name: str, path: str, version: str, permission: str = "Reader") -> None:
        result[name] = Operation("GET", ARM + path + "?api-version=" + version,
                                 ARM_SCOPE, permission)

    arm("account", account, "2025-06-01")
    arm("project", project, "2025-06-01")
    arm("deployments", account + "/deployments", "2025-06-01")
    arm("subscription", sub, "2022-12-01")
    arm("deleted_accounts", sub + "/providers/Microsoft.CognitiveServices/deletedAccounts",
        "2025-06-01")
    arm("roles", account + "/providers/Microsoft.Authorization/roleAssignments", "2022-04-01")
    arm("private_endpoints", account + "/privateEndpointConnections", "2025-06-01")
    arm("rai_policies", account + "/raiPolicies", "2026-09-01")
    arm("policies", group + "/providers/Microsoft.Authorization/policyAssignments", "2023-04-01")
    arm("connections", project + "/connections", "2025-06-01")
    arm("diagnostics", account + "/providers/Microsoft.Insights/diagnosticSettings",
        "2021-05-01-preview", "Monitoring Reader")
    arm("alerts", group + "/providers/Microsoft.Insights/metricAlerts", "2018-03-01",
        "Monitoring Reader")
    arm("budgets", sub + "/providers/Microsoft.Consumption/budgets", "2023-11-01",
        "Cost Management Reader")
    arm("defender", sub + "/providers/Microsoft.Security/pricings/AI", "2024-01-01",
        "Security Reader")
    if region:
        if not re.fullmatch(r"[a-z0-9]+", region):
            raise ValueError("invalid region")
        base = sub + f"/providers/Microsoft.CognitiveServices/locations/{region}"
        arm("models", base + "/models", "2025-06-01")
        arm("usage", base + "/usages", "2025-06-01")
    endpoint = f"https://{target.account}.services.ai.azure.com/api/projects/{target.project}"
    result["agents"] = Operation("GET", endpoint + "/agents?api-version=v1",
                                AI_SCOPE, "Foundry User")
    if target.search:
        arm("search", group + f"/providers/Microsoft.Search/searchServices/{target.search}",
            "2025-05-01")
        if target.search_index:
            result["index"] = Operation(
                "GET", f"https://{target.search}.search.windows.net/indexes/{target.search_index}"
                "?api-version=2026-10-01", "https://search.azure.com/.default",
                "Search Service Contributor (schema read)")
    if target.vault:
        arm("vault", group + f"/providers/Microsoft.KeyVault/vaults/{target.vault}", "2023-07-01")
    if target.workspace:
        arm("siem", group + "/providers/Microsoft.OperationalInsights/workspaces/"
            + target.workspace + "/providers/Microsoft.SecurityInsights/dataConnectors",
            "2025-06-01", "Microsoft Sentinel Reader")
    if target.workspace_id:
        # Fixed aggregate query: no content, principal IDs, trace payloads or arbitrary KQL.
        result["spans"] = Operation(
            "POST", f"https://api.loganalytics.azure.com/v1/workspaces/{target.workspace_id}/query",
            "https://api.loganalytics.io/.default", "Log Analytics Reader",
            {"query": "AppTraces | where TimeGenerated > ago(24h) "
             "| where tostring(Properties) has 'gen_ai.' | summarize SpanCount=count()"})
    return result


@dataclass
class Outcome:
    data: Any = None
    status: str = "PASS"
    reason: str = ""


def _valid_cursor(value: Any, *, version: bool = False) -> TypeGuard[str]:
    pattern = r"[a-zA-Z0-9_-]{1,100}" + (r"(?::[0-9]{1,20})?" if version else "")
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


class AuditClient:
    """Single audited network boundary; redirects/retries are disabled.

    token_provider and http are injectable for offline fixture/contract tests.
    Caller-supplied operations cannot bypass the registry equality check.
    """

    def __init__(self, target: Target, *, dry_run: bool = False, smoke: bool = False,
                 token_provider: Any = None, http: Any = None, auth_timeout: int = 60) -> None:
        self.target = target
        self.dry_run = dry_run
        self.smoke = smoke
        self.registry = operations(target)
        self.calls: list[dict[str, Any]] = []
        self.cache: dict[str, Outcome] = {}
        self.salt = secrets.token_bytes(32)
        self._tokens: dict[str, str] = {}
        self._auth_errors: set[str] = set()
        self._token_provider = token_provider
        self._http = http
        self._agent_names: set[str] = set()
        if not 1 <= auth_timeout <= 900:
            raise ValueError("auth_timeout must be between 1 and 900 seconds")
        self._auth_timeout = auth_timeout

    def identifier(self, value: str) -> str:
        return "hmac-sha256:" + hmac.new(self.salt, value.encode(), hashlib.sha256).hexdigest()

    def set_region(self, region: str) -> None:
        self.registry.update(operations(self.target, region))

    def _token(self, scope: str) -> str:
        if scope in self._auth_errors:
            raise RuntimeError("authentication unavailable for this audience")
        if scope not in self._tokens:
            entry = {"operation": "authentication", "audience": scope,
                     "result": "pending", "method": "credential"}
            self.calls.append(entry)
            try:
                if self._token_provider is None:
                    from azure.identity import AzureCliCredential

                    # az get-access-token rejects --tenant together with --subscription.
                    # Select the subscription, then verify the returned tenant locally.
                    credential = AzureCliCredential(
                        subscription=self.target.subscription, process_timeout=self._auth_timeout)

                    def cli_token(audience: str) -> str:
                        previous = os.environ.get("AZURE_CORE_COLLECT_TELEMETRY")
                        os.environ["AZURE_CORE_COLLECT_TELEMETRY"] = "no"
                        try:
                            token = credential.get_token(audience).token
                        finally:
                            if previous is None:
                                os.environ.pop("AZURE_CORE_COLLECT_TELEMETRY", None)
                            else:
                                os.environ["AZURE_CORE_COLLECT_TELEMETRY"] = previous
                        if self.target.tenant:
                            payload = token.split(".")[1]
                            claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
                            if str(claims.get("tid", "")).lower() != self.target.tenant.lower():
                                raise ValueError("Credential tenant does not match selected tenant")
                        return token

                    self._token_provider = cli_token
                self._tokens[scope] = self._token_provider(scope)
                entry["result"] = "acquired"
            except Exception:  # noqa: BLE001 - never export credential exception text
                entry["result"] = "unavailable"
                self._auth_errors.add(scope)
                raise
        return self._tokens[scope]

    @staticmethod
    def _continuation(initial: str, next_url: str, *, cursor: bool = False,
                      version_cursor: bool = False) -> bool:
        a, b = urlsplit(initial), urlsplit(next_url)
        if (a.scheme, a.netloc, a.path) != (b.scheme, b.netloc, b.path) or b.fragment:
            return False
        original = dict(parse_qsl(a.query, keep_blank_values=True))
        pairs = parse_qsl(b.query, keep_blank_values=True)
        if len(dict(pairs)) != len(pairs):
            return False
        for key, value in pairs:
            if key in original:
                if value != original[key]:
                    return False
            elif cursor:
                if key != "after" or not _valid_cursor(value, version=version_cursor):
                    return False
            elif key not in ("$skiptoken", "skipToken"):
                return False
        return all(dict(pairs).get(k) == v for k, v in original.items())

    def read(self, name: str) -> Outcome:
        if name in self.cache:
            return self.cache[name]
        if name not in self.registry:
            return Outcome(status="MANUAL", reason="Optional resource scope not supplied.")
        operation = self.registry[name]
        # Rebuild the closed registry so mutation of this public dictionary cannot grant access.
        region = getattr(self, "_region", "")
        allowed = operations(self.target, region)
        for agent in self._agent_names:
            allowed["versions:" + agent] = self._versions_operation(agent)
        if name == "smoke" and self.smoke:
            allowed["smoke"] = self._smoke_operation()
        if operation != allowed.get(name):
            raise ValueError("Operation is not in the read-only allow-list")
        if self.dry_run:
            return Outcome(status="SKIP", reason="Dry run: no credential or network access.")
        url = operation.url
        version_cursor = name.startswith("versions:")
        cursor = name == "agents" or version_cursor
        collected: list[Any] = []
        seen: set[str] = set()
        for _ in range(20):
            if url in seen:
                outcome = Outcome(status="ERROR", reason="Repeated continuation URL; incomplete evidence.")
                break
            seen.add(url)
            entry: dict[str, Any] = {
                "operation": "agent_versions" if name.startswith("versions:") else name,
                "method": operation.method,
                "endpointHash": self.identifier(url), "result": "not-sent",
                "permission": operation.permission, "inference": operation.inference,
            }
            try:
                token = self._token(operation.scope)
            except Exception:  # noqa: BLE001
                outcome = Outcome(status="MANUAL", reason="Credential unavailable; sign in to the selected tenant.")
                break
            self.calls.append(entry)
            try:
                if self._http is None:
                    import httpx2 as httpx

                    self._http = httpx.Client(timeout=20, follow_redirects=False, trust_env=False)
                response = self._http.request(operation.method, url,
                                              headers={"Authorization": "Bearer " + token,
                                                       "anthropic-version": "2023-06-01"},
                                              json=operation.payload)
                entry["httpStatus"] = response.status_code
                entry["result"] = "response"
                if response.status_code != 200:
                    status = "MANUAL" if response.status_code in (401, 403) else "ERROR"
                    outcome = Outcome(status=status, reason=f"HTTP {response.status_code}; no conclusion from unavailable evidence.")
                    break
                data = response.json()
                if not isinstance(data, dict):
                    raise ValueError("expected JSON object")
                next_url = data.get("nextLink") or data.get("next_link")
                values = data.get("value", data.get("data"))
                listing = name in {"deployments", "models", "usage", "deleted_accounts", "roles",
                                   "private_endpoints", "rai_policies", "policies", "connections",
                                   "diagnostics", "alerts", "budgets", "agents", "siem"} or name.startswith("versions:")
                if listing and (not isinstance(values, list) or not all(isinstance(v, dict) for v in values)):
                    raise ValueError("Expected a list of metadata objects")
                if isinstance(values, list):
                    collected.extend(values)
                if cursor and "has_more" in data and not isinstance(data["has_more"], bool):
                    raise ValueError("Expected a boolean pagination marker")
                if not next_url and data.get("has_more") is True:
                    last_id = data.get("last_id")
                    if not cursor or not _valid_cursor(last_id, version=version_cursor):
                        outcome = Outcome(status="ERROR", reason="Invalid pagination cursor; incomplete evidence.")
                        break
                    # Build from the registered URL; response data never chooses a host or path.
                    next_url = operation.url + "&after=" + last_id
                if not next_url:
                    outcome = Outcome(data=collected if isinstance(values, list) else data)
                    break
                if (operation.method != "GET" or not isinstance(next_url, str)
                        or not self._continuation(operation.url, next_url, cursor=cursor,
                                                  version_cursor=version_cursor)):
                    outcome = Outcome(status="ERROR", reason="Unsafe continuation rejected; incomplete evidence.")
                    break
                url = next_url
            except Exception:  # noqa: BLE001 - raw exception strings may contain identifiers/tokens
                entry["result"] = "transport-or-json-error"
                outcome = Outcome(status="ERROR", reason="Transport or JSON failure; details omitted for privacy.")
                break
        else:
            outcome = Outcome(status="ERROR", reason="Pagination limit reached; incomplete evidence.")
        self.cache[name] = outcome
        return outcome

    def configure_region(self, region: str) -> None:
        self._region = region
        self.set_region(region)

    def _versions_operation(self, agent: str) -> Operation:
        base = f"https://{self.target.account}.services.ai.azure.com/api/projects/{self.target.project}"
        return Operation("GET", base + f"/agents/{agent}/versions?api-version=v1",
                         AI_SCOPE, "Foundry User")

    def hosted_versions(self) -> Outcome:
        """Read version definitions, including runtime identity; never infer from names."""
        if "hosted_versions" in self.cache:
            return self.cache["hosted_versions"]
        agents = self.read("agents")
        if agents.status != "PASS":
            return agents
        if len(agents.data) > MAX_AGENT_INVENTORY:
            return Outcome(status="ERROR", reason=f"Agent inventory limit ({MAX_AGENT_INVENTORY}) exceeded; incomplete evidence.")
        versions: list[dict[str, Any]] = []
        for agent in agents.data:
            name = agent.get("name", "")
            if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", name):
                return Outcome(status="ERROR", reason="Invalid agent name in inventory; incomplete evidence.")
            self._agent_names.add(name)
            self.registry["versions:" + name] = self._versions_operation(name)
            response = self.read("versions:" + name)
            if response.status != "PASS":
                return response
            if any(not isinstance(v.get("definition"), dict) for v in response.data):
                return Outcome(status="MANUAL", reason="Version definitions unavailable; cannot assess hosted runtimes.")
            versions.extend(v for v in response.data if v["definition"].get("kind") == "hosted")
        result = Outcome(data=versions)
        self.cache["hosted_versions"] = result
        return result

    def _smoke_operation(self) -> Operation:
        return Operation(
            "POST", f"https://{self.target.account}.services.ai.azure.com/anthropic/v1/messages",
            AI_SCOPE, "Foundry User", {"model": self._smoke_model, "max_tokens": 16,
                                      "messages": [{"role": "user", "content": "Reply READY."}]}, True)

    def run_smoke(self, deployment: str) -> Outcome:
        if not self.smoke:
            raise ValueError("Inference requires --smoke")
        self._smoke_model = deployment
        self.registry["smoke"] = self._smoke_operation()
        return self.read("smoke")

    def close(self) -> None:
        if self._http is not None:
            self._http.close()


def _properties(value: dict[str, Any]) -> dict[str, Any]:
    result = value.get("properties")
    return result if isinstance(result, dict) else {}


def _claude(deployments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for item in deployments:
        # Deployments wrap model in properties; regional Models-List does not.
        model = _properties(item).get("model") or item.get("model") or {}
        if isinstance(model, dict) and (str(model.get("format", "")).lower() == "anthropic"
                                       or "claude" in str(model.get("name", "")).lower()):
            result.append(item)
    return result


def evaluate(client: AuditClient, profile: str = "workshop") -> list[dict[str, Any]]:
    """Evaluate configuration evidence without overstating enforcement."""
    if profile not in ("workshop", "regulated"):
        raise ValueError("unknown assessment profile")
    results: list[dict[str, Any]] = []
    posture = "FAIL" if profile == "regulated" else "WARN"

    def add(check: str, status: str, detail: str, reads: tuple[str, ...] = ()) -> None:
        results.append({"id": check, "title": CHECK_TITLES[check], "status": status,
                        "detail": detail, "operations": list(reads)})

    def fetch(check: str, names: tuple[str, ...]) -> list[Any] | None:
        outcomes = [client.hosted_versions() if name == "hosted_versions" else client.read(name)
                    for name in names]
        bad = next((o for o in outcomes if o.status != "PASS"), None)
        if bad:
            add(check, bad.status, bad.reason, names)
            return None
        return [o.data for o in outcomes]

    if client.dry_run:
        for check in CHECK_TITLES:
            add(check, "SKIP", "Dry run: no credential or network access.")
        return results

    account = client.read("account")
    if account.status == "PASS" and isinstance(account.data.get("location"), str):
        region = account.data["location"].lower().replace(" ", "")
        if re.fullmatch(r"[a-z0-9]+", region):
            client.configure_region(region)
    data = fetch("RA-F01", ("account", "project"))
    if data is not None:
        ready = all(_properties(d).get("provisioningState") == "Succeeded" for d in data)
        add("RA-F01", "PASS" if ready else "MANUAL", "Account and project read; provisioning succeeded." if ready else "Provisioning success not established.", ("account", "project"))
    data = fetch("RA-F02", ("models",))
    if data is not None:
        found = _claude(data[0])
        # Regional model listings use model fields at the top level on some API versions.
        found = found or [m for m in data[0] if "claude" in str(m.get("name", "")).lower()]
        add("RA-F02", "PASS" if found else "FAIL", f"Regional Claude offerings: {len(found)}.", ("models",))
    deployments = fetch("RA-F03", ("deployments",))
    if deployments is not None:
        items = _claude(deployments[0])
        names = [str(_properties(d).get("model", {}).get("name", "")).lower().replace(".", "-")
                 for d in items if _properties(d).get("provisioningState") == "Succeeded"]
        tiers = [tier for tier in ("opus", "sonnet", "haiku") if any(tier in n and "5-5" in n for n in names)]
        add("RA-F03", "PASS" if len(tiers) == 3 else "FAIL", f"Claude 5.5 tiers present: {len(tiers)} of 3.", ("deployments",))
    for check in ("RA-F04", "RA-F05"):
        data = fetch(check, ("deployments",))
        if data is None:
            continue
        items = _claude(data[0])
        if not items:
            add(check, "FAIL", "No Claude deployments found.", ("deployments",))
        elif check == "RA-F04":
            versions = Counter(str(_properties(d).get("model", {}).get("version", "")) for d in items)
            status = "MANUAL" if set(versions) - {"1", "2"} else posture if "1" in versions else "PASS"
            add(check, status, f"Hosting from model.version: Azure={versions['2']}; Anthropic={versions['1']}; unknown={sum(v for k, v in versions.items() if k not in ('1', '2'))}.", ("deployments",))
        else:
            # SKU availability does not itself attest residency or contractual processing.
            skus = Counter(d.get("sku", {}).get("name", "unknown") for d in items)
            known = sum(v for k, v in skus.items() if k in ("GlobalStandard", "DataZoneStandard", "Standard", "ProvisionedManaged", "GlobalProvisionedManaged", "DataZoneProvisionedManaged"))
            add(check, "MANUAL", f"Recognized SKU metadata on {known}/{len(items)} Claude deployments. Confirm data zone and processing terms with the residency owner.", ("deployments",))
    data = fetch("RA-F06", ("usage",))
    if data is not None:
        usage = [u for u in data[0] if "claude" in str(u.get("name", {})).lower()]
        valid = [u for u in usage if isinstance(u.get("limit"), (int, float)) and isinstance(u.get("currentValue"), (int, float)) and u["limit"] > 0]
        exhausted = any(u["currentValue"] >= u["limit"] for u in valid)
        add("RA-F06", "FAIL" if exhausted else "MANUAL", f"Claude quota pools read: {len(valid)}. " + ("At least one pool has no headroom." if exhausted else "Allocation headroom alone does not prove RPM/ITPM/OTPM capacity for the class; review learner load."), ("usage",))
    data = fetch("RA-F07", ("subscription",))
    if data is not None:
        enabled = data[0].get("state") == "Enabled"
        add("RA-F07", "MANUAL" if enabled else "FAIL", "Subscription enabled; Marketplace acceptance and offer eligibility require billing-owner review." if enabled else "Subscription is not enabled.", ("subscription",))
    data = fetch("RA-F08", ("deleted_accounts",))
    if data is not None:
        add("RA-F08", "WARN" if data[0] else "PASS", f"Soft-deleted accounts visible in subscription: {len(data[0])}; no purge attempted.", ("deleted_accounts",))
    data = fetch("RA-I01", ("account",))
    if data is not None:
        local = _properties(data[0]).get("disableLocalAuth")
        add("RA-I01", "PASS" if local is True else posture if local is False else "MANUAL", "Local authentication disabled." if local is True else "Local-auth disablement not established.", ("account",))
    for check in ("RA-I02", "RA-I03"):
        sources = ("roles",) if check == "RA-I02" else ("roles", "hosted_versions")
        data = fetch(check, sources)
        if data is None:
            continue
        principals = [client.target.principal_id] if check == "RA-I02" else [v.get("instance_identity", {}).get("principal_id", "") for v in data[1]]
        if not principals:
            add(check, "SKIP", "Complete project inventory contains no hosted versions.", sources)
            continue
        match = all(principal and any(
            _properties(r).get("principalId", "").lower() == principal.lower()
            and _properties(r).get("roleDefinitionId", "").lower().endswith("/" + FOUNDRY_USER)
            and _properties(r).get("scope", "").lower() == client.target.account_path.lower()
            and not _properties(r).get("condition") for r in data[0]) for principal in principals)
        add(check, "PASS" if match else "MANUAL", "Direct, unconditional Foundry User assignment at account scope found for each assessed identity." if match else "Direct account-scope Foundry User grant not established. Check project scope, groups, inheritance, conditions and runtime identity separately.", sources)
    data = fetch("RA-I04", ("agents",))
    if data is not None:
        add("RA-I04", "MANUAL", f"Project agents inventoried: {len(data[0])}. Entra Agent ID and sponsor ownership require an IAM review; no directory-wide scan performed.", ("agents",))
    data = fetch("RA-N01", ("account", "private_endpoints"))
    if data is not None:
        private = any(_properties(e).get("privateLinkServiceConnectionState", {}).get("status") == "Approved" for e in data[1])
        disabled = _properties(data[0]).get("publicNetworkAccess") == "Disabled"
        add("RA-N01", "PASS" if private and disabled else posture, "Public access disabled and an approved private endpoint exists; client DNS/routing still needs validation." if private and disabled else "Private-only access with an approved endpoint not established.", ("account", "private_endpoints"))
    data = fetch("RA-N02", ("account", "project"))
    if data is not None:
        add("RA-N02", "MANUAL", "Account/project network metadata read. Confirm outbound restrictions and hosted-runtime subnet injection with a negative network test.", ("account", "project"))
    data = fetch("RA-N03", ("hosted_versions", "rai_policies"))
    if data is not None:
        hosted, policies = data
        policy_names = {str(p.get("id", "")).lower() for p in policies if p.get("id")}
        missing = 0
        for a in hosted:
            definition = a["definition"]
            config = definition.get("rai_config")
            policy = config.get("rai_policy_name") if isinstance(config, dict) else None
            if not isinstance(policy, str) or policy.lower() not in policy_names:
                missing += 1
        add("RA-N03", "FAIL" if missing else "MANUAL" if hosted else "SKIP", f"Hosted version definitions visible: {len(hosted)}; missing/dangling rai_config: {missing}. " + "References alone do not prove egress enforcement; inspect each deployed version and test blocked destinations.", ("hosted_versions", "rai_policies"))
    data = fetch("RA-S01", ("deployments",))
    if data is not None:
        add("RA-S01", posture if _claude(data[0]) else "MANUAL", "Claude deployment-time filtering coverage differs from GPT. Review application input/output screening, prompt-injection defenses and negative tests; platform configuration alone is insufficient.", ("deployments",))
    for check in ("RA-G01", "RA-G02", "RA-G03"):
        data = fetch(check, ("policies",))
        if data is not None:
            add(check, "MANUAL", f"Visible resource-group policy assignments: {len(data[0])}. Review inherited initiatives, rule bodies, parameters, exemptions and compliance; assignment presence is not enforcement evidence.", ("policies",))
    add("RA-G04", "MANUAL", "Review the gateway token-limit policy and prove the direct inference path is closed. No gateway or negative inference test is implied by this assessment.")
    data = fetch("RA-G05", ("account",))
    if data is not None:
        tags = {str(k).lower() for k, v in data[0].get("tags", {}).items() if isinstance(v, str) and v.strip()}
        missing_tags = {"owner", "costcenter", "environment"} - tags
        add("RA-G05", "WARN" if missing_tags else "PASS", f"Required cost tag keys present: {3 - len(missing_tags)}/3 (owner, costcenter, environment). Values are not exported.", ("account",))
    data = fetch("RA-O01", ("connections",))
    if data is not None:
        has_appinsights = any(_properties(c).get("category") in ("AppInsights", "ApplicationInsights") for c in data[0])
        add("RA-O01", "PASS" if has_appinsights else "WARN", "Application Insights connection metadata found; trace ingestion evaluated separately." if has_appinsights else "No Application Insights connection metadata found.", ("connections",))
    data = fetch("RA-O02", ("spans",))
    if data is not None:
        try:
            count = data[0]["tables"][0]["rows"][0][0]
            if not isinstance(count, int) or count < 0:
                raise ValueError("invalid count")
            add("RA-O02", "MANUAL" if count else "WARN", f"Workspace traces containing gen_ai metadata in last24h: {count}. Aggregate is workspace-scoped; confirm these belong to this project and are valid spans.", ("spans",))
        except (KeyError, IndexError, TypeError, ValueError):
            add("RA-O02", "ERROR", "Unexpected aggregate query response.", ("spans",))
    data = fetch("RA-O03", ("diagnostics",))
    if data is not None:
        enabled = any(any(log.get("enabled") is True for log in _properties(d).get("logs", [])) and any(_properties(d).get(k) for k in ("workspaceId", "storageAccountId", "eventHubAuthorizationRuleId")) for d in data[0])
        add("RA-O03", "PASS" if enabled else "WARN", "Enabled log category and destination found." if enabled else "No enabled diagnostic log category with destination found.", ("diagnostics",))
    data = fetch("RA-O04", ("alerts",))
    if data is not None:
        found = [a for a in data[0] if _properties(a).get("enabled") is True and client.target.account_path.lower() in [s.lower() for s in _properties(a).get("scopes", [])] and _properties(a).get("actions")]
        add("RA-O04", "PASS" if found else "WARN", f"Enabled account-scoped metric alerts with actions: {len(found)}. Thresholds and delivery require an operations review.", ("alerts",))
    data = fetch("RA-R01", ("search",))
    if data is not None:
        p = _properties(data[0])
        private = any(_properties(e).get("privateLinkServiceConnectionState", {}).get("status") == "Approved" for e in p.get("privateEndpointConnections", []))
        good = p.get("disableLocalAuth") is True and str(p.get("publicNetworkAccess", "")).lower() == "disabled" and private
        add("RA-R01", "PASS" if good else posture, "Search key auth and public access disabled." if good else "Search Entra-only/private-only posture not established.", ("search",))
    data = fetch("RA-R02", ("index",))
    if data is not None:
        enabled = data[0].get("permissionFilterOption") == "enabled"
        fields = [f for f in data[0].get("fields", []) if f.get("permissionFilter") in ("userIds", "groupIds", "rbacScope") and f.get("filterable") is True]
        add("RA-R02", "PASS" if enabled and fields else "FAIL", "Permission filter enabled with a filterable permission field; validate caller-token propagation with denied-user tests." if enabled and fields else "Required permission filter or filterable permission field absent.", ("index",))
    data = fetch("RA-K01", ("vault",))
    if data is not None:
        p = _properties(data[0])
        good = p.get("enableRbacAuthorization") is True and p.get("enablePurgeProtection") is True and p.get("enableSoftDelete") is True and (p.get("publicNetworkAccess") == "Disabled" or p.get("networkAcls", {}).get("defaultAction") == "Deny")
        add("RA-K01", "PASS" if good else posture, "Key Vault RBAC, soft delete and purge protection enabled." if good else "Key Vault RBAC/recovery safeguards not all established; no secrets read.", ("vault",))
    data = fetch("RA-C01", ("budgets",))
    if data is not None:
        active = [b for b in data[0] if _properties(b).get("amount", 0) > 0 and any(n.get("enabled") is True and (n.get("contactEmails") or n.get("contactGroups")) for n in _properties(b).get("notifications", {}).values())]
        add("RA-C01", "MANUAL" if active else "WARN", f"Budgets with positive amount and enabled notification recipients: {len(active)}. Confirm effective dates, filters and class ceiling; budgets alert but do not cap spend.", ("budgets",))
    data = fetch("RA-T01", ("defender",))
    if data is not None:
        enabled = _properties(data[0]).get("pricingTier") == "Standard"
        add("RA-T01", "PASS" if enabled else "WARN", "Defender AI plan enabled; verify workload coverage separately." if enabled else "Defender AI plan not enabled.", ("defender",))
    data = fetch("RA-T02", ("siem",))
    if data is not None:
        add("RA-T02", "MANUAL", f"SIEM connector metadata count: {len(data[0])}. Validate applicable connector health, ingestion and alert routing with the SOC.", ("siem",))
    add("RA-E01", "MANUAL", "Review dated evaluations, red-team findings, risk acceptance and release gates with the model-risk owner. No evaluation jobs or model calls were started.")
    return results


def catalog_mapping(root: Path) -> dict[str, dict[str, Any]]:
    import yaml

    tasks: dict[str, dict[str, Any]] = {}
    for path in sorted((root / "catalog" / "tasks").glob("*.yaml")):
        pillar = yaml.safe_load(path.read_text(encoding="utf-8"))
        for task in pillar["tasks"]:
            tasks[task["id"]] = {**task, "pillar": pillar["pillar"]}
    missing = set(CHECK_TITLES) - {c for task in tasks.values() for c in task.get("checks", [])}
    if missing:
        raise ValueError("Catalog does not map every readiness check")
    return tasks


def export_report(client: AuditClient, checks: list[dict[str, Any]], tasks: dict[str, Any],
                  profile: str) -> dict[str, Any]:
    timestamp = datetime.now(UTC).isoformat()
    pillars: dict[str, Any] = {}
    by_id = {c["id"]: c for c in checks}
    for check in checks:
        linked = [t for t in tasks.values() if check["id"] in t.get("checks", [])]
        check["taskIds"] = sorted(t["id"] for t in linked)
        check["ztRefs"] = sorted({z for t in linked for z in t.get("zt_refs", [])})
        check["ztMapping"] = "related catalog references" if check["ztRefs"] else "workshop-specific; no direct ZT equivalent"
    for task_id, task in tasks.items():
        matches = [by_id[c] for c in task.get("checks", []) if c in by_id]
        if not matches:
            continue
        statuses = {c["status"] for c in matches}
        suggestion = "completed" if statuses == {"PASS"} else "not-started" if "FAIL" in statuses else "not-reviewed"
        notes = "\n".join(f"{c['id']} {c['status']}: {c['detail']}" for c in matches)[:1000]
        overrides = pillars.setdefault(task["pillar"], {"taskOverrides": {}})["taskOverrides"]
        overrides[task_id] = {"status": "not-reviewed", "suggestedStatus": suggestion,
                              "notes": notes, "evidence": "Readiness observations only; facilitator review required."}
    counts = Counter(c["status"] for c in checks)
    return {"schemaVersion": "1.0", "generatedAt": timestamp, "profile": profile,
            "dryRun": client.dry_run, "smokeRequested": client.smoke,
            "scope": {"subscriptionHash": client.identifier(client.target.subscription),
                      "accountHash": client.identifier(client.target.account_path),
                      "projectHash": client.identifier(client.target.account_path + "/projects/" + client.target.project)},
            "summary": {s: counts[s] for s in STATUSES}, "checks": checks,
            "apiCalls": client.calls,
            "workshopImport": {"metadata": {"formatVersion": "1.0", "exportDate": timestamp,
                                              "source": "fsi-workshop assess"},
                               "configuration": {"pillars": pillars}}}


def run_assessment(target: Target, *, profile: str = "workshop", dry_run: bool = False,
                   smoke: bool = False, root: Path | None = None,
                   client: AuditClient | None = None, auth_timeout: int = 60) -> dict[str, Any]:
    root = root or Path(__file__).resolve().parents[2]
    tasks = catalog_mapping(root)  # fail before sign-in if the checkout lacks the catalog
    client = client or AuditClient(target, dry_run=dry_run, smoke=smoke, auth_timeout=auth_timeout)
    try:
        checks = evaluate(client, profile)
        smoke_result = None
        if smoke and not dry_run:
            deployments = client.read("deployments")
            candidates = _claude(deployments.data) if deployments.status == "PASS" else []
            candidates = [d for d in candidates if "haiku" in str(_properties(d).get("model", {}).get("name", "")).lower()]
            if candidates:
                smoke_result = client.run_smoke(candidates[0]["name"])
            else:
                smoke_result = Outcome(status="SKIP", reason="No Haiku deployment available for the bounded smoke call.")
        report = export_report(client, checks, tasks, profile)
        if smoke_result:
            report["smoke"] = {"status": smoke_result.status, "detail": smoke_result.reason,
                               "maximumOutputTokens": 16, "maximumRequests": 1}
        return report
    finally:
        client.close()


def write_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
