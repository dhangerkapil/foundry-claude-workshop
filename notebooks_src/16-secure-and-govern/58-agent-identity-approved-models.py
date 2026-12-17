#%% md
# 58 - Agent identity and approved-model governance for Claude

**Duration** 40 minutes | **Tier** Core | **Path** Secure and govern

[![capability: entra-agent-id](https://img.shields.io/badge/entra--agent--id-partial-goldenrod)](../docs/compatibility.md) **Last verified:** 2026-12-15, partial: built-in policy `aafe3651-cb78-4f68-9f81-e7e41509110f` version 1.0.2 read and the Audit assignment created; steps 1 and 2 run offline. **Live run pending (T24)** for step 3, step 5 (Claude) and the complete notebook.

## What you will learn

1. Check that the payments assistant's agent identity (`AGT-016`) can never act as a checker, and find the people whose maker and checker rights are only safe because a per-payment control exists.
2. Find the agents in Meridian's estate that have no Entra Agent ID, no accountable owner or sponsor, or no model-inventory record.
3. Read the deployments in your Foundry resource and see which ones the built-in Azure Policy "Foundry model deployments should only use approved models" would mark non-compliant, and which pass that policy but are still outside the approved model inventory.
4. Assign that policy with the **Audit** effect at a dedicated `fsiws-gov-rg` resource group, never Deny and never at a shared or subscription scope.
5. Ask Claude to draft the model-risk committee note from the facts only.

## Example scenario and your role

You are the **AI governance lead** at Meridian Financial Group (S20, governed agent estate). The model-risk committee meets tomorrow. It wants three answers: can any AI agent approve a payment, which agents have no accountable identity, and which deployed models are outside the approved inventory. The committee accepts evidence, not assurances.

## Architecture

```mermaid
flowchart LR
  L[Learner notebook] -->|read| D[D07 approver directory and D08 agent estate]
  L -->|az, read only| R[Foundry resource: deployment list]
  L -->|az, Audit only| P[Azure Policy assignment at fsiws-gov-rg]
  L -->|Messages API, Entra token| F[Claude deployment in Microsoft Foundry]
```

Text equivalent: the notebook reads two synthetic datasets from the repository, lists the model deployments in your Foundry resource through the Azure CLI (read only), optionally creates one Azure Policy assignment with the Audit effect in a dedicated resource group, and sends one Messages API request to Claude with an Entra ID token. Nothing is denied or deleted, and no deployment changes.

## Prerequisites and cost ceiling

- [Setup and preflight](../00-setup/README.md) passed, with the `small` role pointing at a Claude Haiku 5.5 deployment, and `AZURE_RESOURCE_GROUP` set to the resource group of your Foundry resource.
- Reader on the Foundry resource for step 3.
- For step 4 only: Resource Policy Contributor (or Owner) on a resource group you create for the workshop, named `fsiws-gov-rg`. If you lack it, leave `APPLY_POLICY = False`: the notebook reads an existing assignment, or prints the command for your facilitator.
- **Cost ceiling: USD 0.02 per learner per run, enforced** by `BudgetGuard(max_usd=0.02)` before the one Claude request. Azure Policy assignments and Audit evaluations have no charge.

## Data classification

All payment and estate data is synthetic and classified Public: the D07 approver directory (`data/synthetic/payments_ops/approver_directory.json`) and the D08 agent estate (`data/synthetic/agent_estate_cost.jsonl`). Step 3 reads real deployment metadata from your own Foundry resource; the notebook prints model names and counts only, never deployment, resource or subscription names.

## Environment variables and authentication

| Variable | Purpose | Required |
|---|---|---|
| `ANTHROPIC_FOUNDRY_RESOURCE` or `ANTHROPIC_FOUNDRY_BASE_URL` (via `config/models.yaml`) | Locates your Claude deployment and Foundry resource | Required |
| `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP` | Where the Foundry resource lives (step 3) and the subscription for step 4 | Required for steps 3 and 4 |
| `FSIWS_GOV_RG` | The dedicated policy resource group; defaults to `fsiws-gov-rg` | Optional |

Authentication is Entra ID only: `DefaultAzureCredential` for Claude and your `az login` session for the management plane. The first code cell removes any API key variable from the kernel.

## Minimum live path and safe stop point

Steps 1 and 2 run offline. Steps 3 and 5 are the live path. **Safe stop point: after step 3** you have the identity and estate findings and the approved-model verdicts for your own resource. Step 4 needs policy rights; step 5 adds the committee note.

#%% code
import json, os, sys
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_FOUNDRY_API_KEY"):
    os.environ.pop(name, None)
from fsi_workshop import agent_governance as ag
from fsi_workshop.azcli import az_json
from fsi_workshop.config import Settings, load_env
load_env()
settings = Settings.from_env()
GOV_RG = os.getenv("FSIWS_GOV_RG", "fsiws-gov-rg")
APPLY_POLICY = False  # set True only if you hold policy rights on GOV_RG
print("approved model inventory:", ", ".join(ag.APPROVED_MODEL_INVENTORY))

#%% md
## Step 1: maker, checker and the agent identity

POL-PAY-001 separates the person who prepares a payment (maker) from the person who approves it (checker), and says an AI agent never approves. In Entra terms that means the agent's own identity, not a person's, and no checker rights on it. Read the approver directory and check it.

Expected output: no `violation` rows, and one `control` row for `PAYOPS-03`, a senior operator who holds both maker and checker rights. That is acceptable only because notebook 57's policy denies a checker who made the same payment.

#%% code
directory = ag.load_approver_directory()
agent = next(r for r in directory if r["kind"] == "ai_agent")
print(f"agent identity {agent['approver_id']}: can_make={agent['can_make']} can_check={agent['can_check']} limit=${agent['approval_limit_usd']:,} group={agent['entra_group']}")
identity = ag.identity_findings(directory)
for f in identity:
    print(f"{f['severity']:<10} {f['principal']:<10} {f['reason']}")
assert not [f for f in identity if f["severity"] == "violation"], "fix identity violations before go-live"

#%% md
## Step 2: identity gaps across the agent estate

Every deployed agent needs its own Entra Agent ID, a named owner and an accountable sponsor, a model-inventory record, and approved deployments. D08 lists 26 agents across Meridian's business lines. Model-version approval and deployment approval are separate: AGT-021 and AGT-023 use approved 5.5 models through deployments that are not registered in the approved AI inventory.

Expected output: `missing_entra_agent_id` AGT-007 and AGT-022; `missing_owner_or_sponsor` AGT-021 and AGT-023; `not_in_model_inventory` AGT-015 and AGT-023; and `unapproved_deployment` AGT-021 and AGT-023. The assertion checks the deployment finding against D08's answer key.

#%% code
estate = ag.estate_identity_gaps()
from fsi_workshop.data import synthetic_dir
answer_key = json.loads((synthetic_dir() / "agent_estate_cost_answer_key.json").read_text(encoding="utf-8"))
assert estate["unapproved_deployment"] == answer_key["governance_gaps"]["unapproved_deployment"]
for gap, ids in estate.items():
    print(f"{gap:<26} {len(ids)}: {', '.join(ids)}")

#%% md
## Step 3: approved models in your own Foundry resource

The built-in policy `aafe3651-cb78-4f68-9f81-e7e41509110f` marks a deployment non-compliant when its publisher is not in `allowedPublishers` and its asset id matches none of `allowedAssetIds`. Meridian allows Anthropic and OpenAI. The notebook mirrors that rule over your deployment list so you see the verdict before any assignment exists. The management-plane list does not carry the policy's data-plane `publisher` alias, so the mirror uses `model.format` and labels it.

Then the stricter layer: a publisher can be allowed while a specific model version is not in the approved inventory, for example an older Claude version.

Expected output: two tables of model, publisher, verdict and count. Claude 5.5 deployments are `Compliant` and `approved`; publishers other than Anthropic and OpenAI are `NonCompliant`; older Claude versions are `Compliant` but `needs_model_risk_review`.

#%% code
from fsi_workshop.config import load_models_config
resource = load_models_config().foundry.resource
ok, deployments = az_json("cognitiveservices", "account", "deployment", "list", "--name", resource,
                          "--resource-group", settings.resource_group, "--subscription", settings.subscription_id, timeout=600)
if not ok:
    why = str(deployments)[:300]
    for secret, placeholder in ((settings.subscription_id, "<subscription-id>"), (settings.resource_group, "<resource-group>"), (resource, "<your-foundry-resource>")):
        why = why.replace(secret, placeholder) if secret else why
    raise RuntimeError(f"deployment list failed (needs Reader on the Foundry resource; a slow az may need a longer timeout): {why}")
mirror = ag.mirror_approved_models_policy(deployments)
inventory = ag.inventory_findings(deployments)
policy_summary, inventory_summary = ag.summarize(mirror), ag.summarize(inventory)
print(f"{len(deployments)} deployments; publisher source: {mirror[0]['publisher_source'] if mirror else 'n/a'}")
print("-- approved-models policy mirror (Audit verdict)")
for publisher, model_name, verdict, n in policy_summary:
    print(f"  {publisher:<10} {model_name:<28} {verdict:<13} x{n}")
print("-- model inventory")
for publisher, model_name, verdict, n in inventory_summary:
    print(f"  {publisher:<10} {model_name:<28} {verdict:<24} x{n}")

#%% md
## Step 4: assign the policy with the Audit effect

`ag.assignment_request` builds the `az policy assignment create` arguments and refuses Deny, Disabled, a missing subscription, and any resource group that is not a dedicated `fsiws-gov-*` group. Audit records non-compliance; it never blocks a deployment. Deny at a shared scope could stop other teams' work, so this workshop never uses it.

With `APPLY_POLICY = False` the cell reads the assignment if it already exists (your facilitator may have created it) and otherwise prints the command. Policy evaluation takes up to 30 minutes after assignment; the compliance state for a resource group with no Foundry resource is `no applicable resources`, which is why step 3 mirrored the rule.

Expected output: `assignment fsiws-approved-models-audit: effect=Audit, publishers=['Anthropic', 'OpenAI'], enforcement=Default`, or the command to run.

#%% code
args = ag.assignment_request(settings.subscription_id, GOV_RG)
scope = args[args.index("--scope") + 1]
if APPLY_POLICY:
    ok, created = az_json("group", "create", "--name", GOV_RG, "--location", load_models_config().foundry.region or "eastus2",
                          "--tags", "lab=58", "purpose=fsi-workshop", "--subscription", settings.subscription_id, timeout=600)
    print("resource group:", "ready" if ok else str(created)[:200])
    ok, assignment = az_json(*args, timeout=600)
else:
    ok, assignment = az_json("policy", "assignment", "show", "--name", ag.ASSIGNMENT_NAME, "--scope", scope,
                             "--subscription", settings.subscription_id, timeout=600)
if ok and isinstance(assignment, dict):
    params = assignment.get("parameters") or {}
    print(f"assignment {assignment.get('name')}: effect={params.get('effect', {}).get('value')}, "
          f"publishers={params.get('allowedPublishers', {}).get('value')}, enforcement={assignment.get('enforcementMode')}")
    assert params.get("effect", {}).get("value") == "Audit"
else:
    print("No assignment yet. With policy rights on the dedicated group, run:")
    print("az " + " ".join(args).replace(settings.subscription_id, "<subscription-id>"))

#%% md
## Step 5: Claude drafts the committee note

Claude gets the findings as JSON and nothing else, and must say which items need a human owner's decision. The request allows 1,024 output tokens on Haiku 5.5. A blank answer or any stop reason other than `end_turn` stops the cell after recording usage. Read the draft against the tables above. Every agent ID and model name it mentions must appear there.

Expected output: a note of at most 150 words that says the agent identity cannot approve payments, names AGT-007 and AGT-022 as missing an Entra Agent ID, and lists the out-of-inventory models; then token counts and the cost estimate.

#%% code
from fsi_workshop.budget import BudgetGuard, OtpmPacer, estimate_usd
from fsi_workshop.clients import workshop_client
from fsi_workshop.thinking import output_cap, thinking_off
client, model, cfg = workshop_client("small")
client = client.with_options(max_retries=0)
guard = BudgetGuard(max_usd=0.02, max_requests=1, label="58")
prompt = ag.committee_prompt(identity, estate, policy_summary, inventory_summary)
# Thinking off where the model allows it (Haiku 5.5: disabled), and a cap with room for any thinking it can still emit.
cap = OtpmPacer.cap(model, output_cap(model, 1_024))
guard.check_before_request(model, projected_input=len(prompt) // 3, projected_output=cap)
msg = client.messages.create(model=model.deployment, max_tokens=cap, messages=[{"role": "user", "content": prompt}], **thinking_off(model))
guard.record(model, msg.usage)
note = "".join(b.text for b in msg.content if b.type == "text")
if msg.stop_reason != "end_turn" or not note.strip():
    raise RuntimeError(f"Incomplete committee note (stop_reason={msg.stop_reason}). Keep the tables for review.")
print(note)
print(f"\n{msg.usage.input_tokens} input / {msg.usage.output_tokens} output tokens, estimated USD {estimate_usd(model, msg.usage.input_tokens, msg.usage.output_tokens):.5f}")
print(guard.summary())
unknown = sorted({t for t in __import__("re").findall(r"AGT-\d{3}", note)} - {a for ids in estate.values() for a in ids} - {agent["approver_id"]})
print("agent ids in the note that are not in the findings:", unknown or "none")

#%% md
## Failure injection: grant the agent checker rights

Give `AGT-016` checker rights and a USD 50,000 limit in a copy of the directory and run step 1's check again. This is the misconfiguration an access review must catch.

Expected error: `violation  AGT-016  agent_can_approve`. Then try `ag.assignment_request(settings.subscription_id, GOV_RG, effect="Deny")` and a shared resource group name: both raise `ValueError` before anything reaches Azure.

#%% code
import copy
bad = copy.deepcopy(directory)
for row in bad:
    if row["kind"] == "ai_agent":
        row.update(can_check=True, approval_limit_usd=50_000)
for f in ag.identity_findings(bad):
    print(f"{f['severity']:<10} {f['principal']:<10} {f['reason']}")
for effect, rg in (("Deny", GOV_RG), ("Audit", settings.resource_group or "shared-rg")):
    try:
        ag.assignment_request(settings.subscription_id, rg, effect=effect)
        print("Unexpected: the request was accepted")
    except ValueError as exc:
        print(f"refused {effect} at the requested group: {exc}")

#%% md
## Why this works

Identity and model approval are separate controls, and Claude is governed by both without knowing it. The agent's Entra identity decides what it can touch; its directory row decides that it can never be a checker; the policy decides which publishers may be deployed; the inventory decides which model versions are approved for use. None of these is a prompt, so none can be talked around. The Audit effect is a deliberate choice for a shared estate: it gives you evidence first, and a Deny assignment is a change for the platform team to make at its own scope, after the evidence shows what would break. Change one design choice and see what breaks: if the inventory check were dropped, the older Claude deployments in step 3 would pass because their publisher is allowed.

## Security and responsible-AI checkpoint

- The AI agent has its own identity and no checker rights; a person's identity is never shared with an agent.
- Every check fails closed: a missing publisher, a malformed directory row or a duplicate principal is a finding, not a pass.
- Policy is Audit only, at a dedicated resource group. The helper refuses Deny and any shared scope.
- The committee note is a draft. A human owner decides each gap; Claude does not.
- The notebook prints model names and counts, never deployment, resource or subscription names.
- See [responsible AI guidance](../docs/governance/responsible-ai.md).

## Knowledge check

1. Why does an older Claude version pass the approved-models policy but fail the inventory check?
2. Why does this lab use Audit rather than Deny?
3. What makes `PAYOPS-03` acceptable, and what would make it a violation?

<details>
<summary>Answers</summary>

1. The policy allows by publisher; the inventory approves specific models. Use `allowedAssetIds` or the inventory for version-level control.
2. Audit gives evidence without blocking anyone; Deny at a shared scope can stop other teams' deployments and is a platform-team change.
3. A per-payment control (notebook 57) denies a checker who made the same payment. Without that control, holding both rights would breach four-eyes.

</details>

## Stretch challenge (optional)

Replace `allowedPublishers` with `allowedAssetIds` that name only the Claude 5.5 models, rerun the mirror with `ag.mirror_approved_models_policy(deployments, allowed_publishers=[], allowed_asset_ids=[...])`, and compare the result with the inventory check. It needs no new Azure resources.

## Cleanup

Step 4 can create the `fsiws-gov-rg` resource group and the `fsiws-approved-models-audit` assignment. Both have no running cost. Remove them with the commands in [the cleanup inventory](../docs/delivery/cleanup.md) when the workshop ends. The notebook writes no local files.

## Accessibility notes

Every verdict is printed as text; nothing relies on colour. The architecture diagram has a full text equivalent above. Tables are fixed-width text that a screen reader reads row by row.

## References

- [Built-in policy definitions for Azure AI services](https://learn.microsoft.com/azure/ai-services/policy-reference)
- [Role-based access control for Microsoft Foundry](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry)
- [Azure Policy effects: Audit and Deny](https://learn.microsoft.com/azure/governance/policy/concepts/effect-basics)
- [Hosted agent RBAC helper (azure-sdk-for-python, pinned)](https://github.com/Azure/azure-sdk-for-python/blob/e5345c9da5382ac718401360bd48bda350e3e3c3/sdk/ai/azure-ai-projects/samples/hosted_agents/rbac_util.py#L93-L132)
- [Claude in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models)
