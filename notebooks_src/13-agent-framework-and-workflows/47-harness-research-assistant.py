#%% md
# 47 - A harness agent with skills: research and portfolio-risk assistant

**Duration** 60 minutes | **Tier** Core | **Path** Agent Framework and workflows

[![capability: agent-framework-harness](https://img.shields.io/badge/agent--framework--harness-custom-blue)](../docs/compatibility.md) **Accepted on 17 December 2026** with Claude Haiku 5.5 on Azure, `agent-framework-core` 1.27.0 and `agent-framework-anthropic` 1.0.0b261112.

## What you will learn

1. Build a Microsoft Agent Framework **harness agent** with `create_harness_agent` on Claude in Microsoft Foundry, and decide which harness features to switch off.
2. Package domain know-how as **file-based skills** (`SKILL.md` plus references) that Claude discovers from a short description and loads only when a question needs them.
3. Keep every number deterministic: Claude reads the portfolio and the mandate through function tools and never does the arithmetic itself.
4. Put an **approval gate** on the one tool that proposes a change, and answer the approval request as the advisor.

## Example scenario and your role

You are a **private-banking advisor** at Meridian Wealth & Markets (S13, research and portfolio-risk review). Your client Quentin Norland (`MFG-C-10016` in the synthetic customer file) has a balanced-income account, mandate `IPS-10016`. Before the quarterly review you ask the assistant how concentrated the account is and whether it is within mandate. Meridian's suitability procedure `POL-WLT-001` section 4 sets the boundary: AI may prepare research, the advisor makes and documents every recommendation. The assistant can propose a rebalance; only you can approve it, and an approved proposal is a record for your review, not an order.

## Architecture

```mermaid
flowchart LR
  L[Advisor notebook] -->|agent.run with session| H[Harness agent]
  H --> AP[Tool approval middleware]
  AP --> B[Chat middleware: BudgetGuard]
  B -->|Messages API, Entra token| F[Claude deployment in Microsoft Foundry]
  H --> SK[Skills provider: concentration-risk, mandate-review]
  F -->|load_skill / read_skill_resource| SK
  F -->|tool_use| T[Read-only tools: portfolio, score, mandate, notes, POL-WLT-001]
  F -->|tool_use| P[propose_rebalance: approval required]
  P -->|approval request| L
```

Text equivalent: the notebook calls `agent.run` on a harness agent built by `create_harness_agent`. The harness adds a tool-approval middleware in front of the agent and a skills provider that advertises two skills by name and description. A chat middleware checks the `BudgetGuard` ceiling before each Messages API request, which goes to the Claude deployment in Microsoft Foundry with an Entra ID token. Claude can load a skill and read its reference files (auto-approved, read only), and call five read-only function tools over synthetic data. When it calls `propose_rebalance`, the approval middleware stops the run and returns an approval request to the notebook; the advisor's answer is sent back as the next message. Web search, shell, file memory, the todo list, agent modes and background agents are switched off. Nothing is created in Azure.

## Prerequisites and cost ceiling

- [Setup and preflight](../00-setup/README.md) passed, with the `small` role pointing at a Claude Haiku 5.5 deployment.
- The `agent-framework` extra installed, pinned as in [notebook 45](45-agent-framework-claude.ipynb). Notebook 45 is recommended first: this lab reuses its client and budget middleware.
- **Cost ceiling: USD 0.17 per learner per run, enforced by three guards.** The main `BudgetGuard(max_usd=0.08, max_requests=16)` sits in the chat middleware of steps 3-5 and checks every model call at the full `max_tokens` output before it is sent. The failure-injection cell uses a fresh `BudgetGuard(max_usd=0.08, max_requests=1)` (one request at most), and the unsupported-parameter negative test its own `BudgetGuard(max_usd=0.01, max_requests=1)`. A harness turn makes several model calls (one per skill load and tool round), so the request cap matters as much as the dollar cap.

## Data classification

All data is synthetic and classified Public. The client comes from the Meridian customer file (D01, `data/synthetic/meridian_customers.jsonl`) and the suitability procedure from the Meridian policy corpus (D05, `POL-WLT-001_v2.0.md`). The holdings, issuers, values, mandate `IPS-10016` and research notes are invented and defined in `src/fsi_workshop/research_harness.py`; every issuer name is marked fictional. No real client, security or market data is used.

## Environment variables and authentication

| Variable | Purpose | Required |
|---|---|---|
| `ANTHROPIC_FOUNDRY_RESOURCE` or `ANTHROPIC_FOUNDRY_BASE_URL` (via `config/models.yaml`) | Locates your Claude deployment | Required (one of them) |
| `AZURE_TENANT_ID` | Pins the Entra tenant for `DefaultAzureCredential` | Optional |

Authentication is Entra ID only, through the same `AnthropicFoundryClient` and `azure_ad_token_provider` as notebook 45. The first cell removes every API key variable and the helper refuses to build a client while one is set.

## Minimum live path and safe stop point

The minimum live path is steps 1 to 4. **Safe stop point: after step 4** you have seen a skill loaded on demand and a grounded risk answer. Step 5 adds the approval gate.

#%% code
import os, sys
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_FOUNDRY_API_KEY"):
    os.environ.pop(name, None)
from importlib.metadata import version
from fsi_workshop import research_harness as rh
from fsi_workshop.budget import BudgetGuard
for pkg in ("agent-framework-core", "agent-framework-anthropic"):
    print(f"{pkg:<28} {version(pkg)}")
print("client:", rh.CUSTOMER_ID, rh.customer_name())

#%% md
## Step 1: the data and the deterministic answers

Before any model is involved, look at what the tools return. The concentration score (HHI x 100) says the account is well diversified, yet the mandate check finds three breaches. Keep both in mind: a good answer from Claude has to reconcile them.

Expected output: eleven holdings totalling `$862,000`, a score of `11` (`Well diversified`, largest `NRVX` at `20.9`), and three breaches: `IPS-1 NRVX 20.9`, `IPS-2 Technology 30.6`, `IPS-3 Cash 2.8`.

#%% code
print(rh.get_portfolio())
print(rh.score_concentration())
for b in rh.mandate_breaches():
    print(b["clause"], b["subject"], b["actual_pct"], "limit", b["limit_pct"])

#%% md
## Step 2: skills are files

A skill is a folder with a `SKILL.md` (a name, a description and instructions) and optional reference files. Only the name and description go into Claude's context up front; the body is loaded when Claude calls `load_skill`. This lab's skills have no scripts, and the helper switches script discovery off (`script_extensions=()`), so `run_skill_script` has nothing to run.

Expected output: `concentration-risk` and `mandate-review` with their descriptions, and the files in each folder.

#%% code
from agent_framework import SkillsSourceContext
provider = rh.skills_provider()
skills = await provider._source.get_skills(SkillsSourceContext(agent=None))
for s in skills:
    print(f"{s.frontmatter.name}: {s.frontmatter.description[:90]}...")
for path in sorted((REPO_ROOT / rh.SKILLS_DIR).rglob("*.md")):
    print("  ", path.relative_to(REPO_ROOT / rh.SKILLS_DIR).as_posix())

#%% md
## Step 3: build the harness

`create_harness_agent` turns a chat client into an agent with a set of built-in capabilities. Most of them are on by default; for a wealth desk you choose deliberately. The helper switches off web search, file memory, the todo list and agent modes, and passes no shell and no background agents. It keeps the tool-approval middleware and auto-approves only the two read-only skill tools.

Expected output: the agent name `meridian-research-assistant`, six function tools with `propose_rebalance` the only one marked `always_require`, and the context providers the harness added (history and skills).

#%% code
from fsi_workshop import af_claude
client, model = af_claude.foundry_chat_client("small")
ledger = rh.HarnessLedger(guard=BudgetGuard(max_usd=0.08, max_requests=16, label="47"), spec=model)
agent = rh.build_harness(client, ledger)
print("agent:", agent.name, "| deployment:", model.deployment)
for t in agent.default_options["tools"]:
    print(f"  {t.name:<22} {t.approval_mode}")
print("providers:", [type(p).__name__ for p in agent.context_providers])

#%% md
## Step 4: a question that needs a skill

Create an `AgentSession` with `agent.create_session()`. Keep this session through step 5 so the approval middleware can match the advisor's decision to the pending proposal.

Ask how concentrated the account is. Claude sees the `concentration-risk` description, loads the skill, reads its reference and calls the scoring tool. Read the audit rows to see the order: skill first, then tools.

Expected output: an answer that gives the score `11` and band, says `NRVX` at `20.9%` is above the 10% single-issuer limit and cites `[IPS-1]` and `[RN-101]`; audit rows that start with `load_skill` and include `score_concentration`.

#%% code
session = agent.create_session()
r1 = await agent.run("Before Quentin's review: how concentrated is his account, and is any single holding a concern?", session=session)
print(r1.text)
for row in ledger.tool_calls:
    print("audit:", row["tool"], row["arguments"])

#%% md
## Step 5: the approval gate

Ask for a mandate review. The `mandate-review` skill tells Claude to propose one rebalance when a single change cures the breaches. When Claude calls `propose_rebalance`, the run stops and returns an approval request instead of running the tool. You are the advisor: read the arguments, then decide. Change `APPROVE` to `False` and re-run from this cell to see the declined path.

Expected output: an approval request for `propose_rebalance` with `ticker` `NRVX`, `action` `reduce` and a target weight near `10`, then (approved) a final answer that says proposal `PRP-001` was recorded for advisor review, cites `[IPS-1]`, `[IPS-2]`, `[IPS-3]` and `[WLT-4]`, and does not claim an order was placed. The ledger shows one proposal.

#%% code
APPROVE = True
r2 = await agent.run("Is the account within mandate IPS-10016? If not, prepare what I need to fix it.", session=session)
requests = rh.approval_requests(r2)
print(r2.text or "(the run is waiting for the advisor)")
for req in requests:
    print("approval request:", req.function_call.name, req.function_call.parse_arguments())
if requests:
    r3 = await agent.run(rh.approval_message(requests[0], approved=APPROVE), session=session)
    print(r3.text)
print("proposals:", ledger.proposals)
print(ledger.guard.summary())

#%% md
## Failure injection: the request cap stops a runaway loop

A harness agent can make several model calls in one `run`. Give the capped agent its own session so this exercise starts with no advisor history. Agent Framework 1.27 requires a session whenever tool approval is enabled, even for a read-only question. After the first call, the chat middleware blocks the next request with `MiddlewareFailure`.

Expected error: `MiddlewareFailure` naming `47-cap`, and `requests sent: 1`.

#%% code
from agent_framework import MiddlewareFailure
capped = rh.HarnessLedger(guard=BudgetGuard(max_usd=0.08, max_requests=1, label="47-cap"), spec=model)
capped_agent = rh.build_harness(client, capped)
capped_session = capped_agent.create_session()
try:
    await capped_agent.run("Score the concentration of the account and explain it.", session=capped_session)
    print("Unexpected: the run finished inside one request.")
except MiddlewareFailure as exc:
    print("MiddlewareFailure:", str(exc)[:200])
print("requests sent:", capped.guard.usage.requests)

#%% md
## Inventory check: a skill that does not exist

This is a local check, not a provider call: it looks the invented skill `place-trade` up in the list the skills source returned in step 2. The provider only advertises, and `load_skill` only serves, skills in that list, so a prompt that names an invented skill cannot pull in arbitrary content. No model is called.

Expected output: `False -> not found; available: ['concentration-risk', 'mandate-review']`.

#%% code
names = [s.frontmatter.name for s in skills]
print("place-trade" in names, "->", "not found; available:", names)

#%% md
## Negative test: a parameter Claude 5.5 rejects

The reference deployments reject `temperature` (known issue `temperature-removed-in-sdk-1x`). The framework's Anthropic provider silently drops it from `agent.run` options, so the probe from notebook 45 sends it through the SDK client the framework client holds (`client.anthropic_client`, `extra_body`). One request at `max_tokens=16`, with its own guard.

The 17 December 2026 run returned `status 400` with `temperature: Extra inputs are not permitted`. Expect HTTP 400. The message can vary by API version.

#%% code
result = await af_claude.unsupported_parameter_probe(
    client, model, BudgetGuard(max_usd=0.01, max_requests=1, label="47-400"), parameter="temperature")
print("status", result["status"], "->", result["error"])

#%% md
## Why this works

A harness is a set of opinions about what an agent should be able to do: remember, plan, search, run shell commands, spawn helpers. Each one is useful for a personal assistant and each one is a new boundary for a regulated desk. `create_harness_agent` lets you keep the loop, the history and the approval middleware while switching the rest off one flag at a time. Skills move know-how out of the system prompt into files a reviewer can read and version: the model sees a one-line description of each and loads the body only when it needs it, which keeps the prompt short and makes it auditable which procedure was followed (the `load_skill` audit row). The numbers stay in code. Change one choice and see what breaks: delete the `score_concentration` tool and Claude will estimate weights itself; drop `auto_approval_rules` and every skill load becomes an approval request; give the skills source a script runner and a `.py` in a skill folder becomes code the model can execute.

## Security and responsible-AI checkpoint

- The approval gate is in code (`approval_mode="always_require"` plus the harness's approval middleware), and the approved tool only records a proposal. POL-WLT-001 section 4: the advisor decides and documents.
- Skills are content that goes into the model's context. Load them only from a folder you control and review like code; a skill from an untrusted source is a prompt-injection channel. This lab disables skill scripts entirely.
- Web search is off. A research assistant that searches the web brings untrusted text into the same context as client data; if you turn it on, do it in a separate agent with no client data, as the upstream sample does with a background research agent.
- Research notes and portfolio data can be client information in a real deployment. The audit rows hold tool arguments: decide where they are stored and for how long.
- The output is research for the advisor, not personalised advice to the client. See [responsible AI guidance](../docs/governance/responsible-ai.md).

## Knowledge check

1. The concentration score says "Well diversified" but the mandate check finds a breach. Why do both hold?
2. Why are `load_skill` and `read_skill_resource` auto-approved but `propose_rebalance` is not?
3. What did the helper switch off in `create_harness_agent`, and which one would you turn on first for a real research desk?

<details>
<summary>Answers</summary>

1. HHI measures how spread the whole portfolio is; eleven holdings give a low score even when one is 20.9%. The mandate sets a hard per-issuer limit (10%), which the score does not test. The skill's reference says to flag any issuer above 10% whatever the score.
2. The skill tools only read reviewed files. `propose_rebalance` is an action on the client's account (even as a proposal), so a human decides each call.
3. Web search, file memory, todo, modes, shell and background agents. Defensible answers vary; a common first choice is file memory scoped per client, after deciding its retention.

</details>

## Stretch challenge (optional)

Add a third skill, `income-check`, with a reference that sets a minimum portfolio yield of 3%, and a read-only tool that returns each holding's yield (invent them; keep them synthetic). Ask whether the proposed rebalance lowers the account's income. It needs no new Azure resources.

## Cleanup

This notebook creates no Azure resources and writes no files. The session and the proposal ledger live in the kernel's memory. See [the cleanup inventory](../docs/delivery/cleanup.md).

## Accessibility notes

All output is plain text. Audit rows, approval requests and the ledger summary are single lines a screen reader reads in order; nothing relies on colour. The architecture diagram has a full text equivalent above.

## References

- [Agent Framework Python harness sample with an explicit session](https://github.com/microsoft/agent-framework/blob/ff6531747e6800b58492dba9a2f9d09de049c519/python/samples/01-get-started/06_agent_harness.py)
- [Agent Framework Python: build_your_own_claw harness sample (SHA b9385bb)](https://github.com/microsoft/agent-framework/tree/b9385bb774ec1d3a19d736606c38618cc4c75f21/python/samples/02-agents/harness/build_your_own_claw)
- [Agent Framework Python, tag python-1.27.0: harness package source](https://github.com/microsoft/agent-framework/tree/5aac71c017b46647006afc475825accb54694523/python/packages/core/agent_framework/_harness)
- [Agent Skills specification](https://agentskills.io/)
- [Claude in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models)
