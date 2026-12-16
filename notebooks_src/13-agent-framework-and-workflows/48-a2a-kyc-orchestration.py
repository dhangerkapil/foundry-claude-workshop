#%% md
# 48 (extension) - A2A: a KYC orchestrator with sanctions and adverse-media agents

**Duration** 60 minutes | **Tier** Extension | **Path** Agent Framework and workflows

[![capability: a2a](https://img.shields.io/badge/a2a-agent--framework--a2a-blue)](../docs/compatibility.md) Last verified end to end: live run pending (T24). Offline tests cover the A2A servers, card discovery, the specialists and the failure paths; the Claude cells have not yet run against a deployment.

## What you will learn

1. Serve agents over the **Agent2Agent (A2A) protocol** with Agent Framework `A2AExecutor` and the `a2a-sdk` server, discover them from their **agent cards**, and call them with Agent Framework **`A2AAgent`**.
2. Keep each specialist narrow: a deterministic **sanctions-screening** agent and a Claude **adverse-media** agent, each with one advertised skill.
3. Let a Claude **orchestrator** (Microsoft Agent Framework) choose the delegations and draft a screening summary that cites the evidence each agent returned.
4. Handle what a caller must expect: a `completed` task, a `failed` task, and an agent with no card to discover.

## Example scenario and your role

You are a **KYC analyst** at Meridian Bank (S02, onboarding due diligence). Two onboarding files arrive: `KYC-2026-4001` (Mei Lindqvist, a sole proprietor) and `KYC-2026-4003` (Rafael Nakamura, trustee of a discretionary trust). Screening is split between two teams' agents, and an orchestrator assembles their results for you. Meridian's screening procedure `POL-AML-004` says a name scoring 0.85 or more is a potential match (s.2), only Financial Crime Compliance may disposition it (s.3) and the identifiers compared are recorded (s.5). `POL-AML-002` s.3 lists the enhanced due diligence triggers. The agents prepare evidence; you decide.

## What "A2A" means in this notebook

The protocol is real: each specialist is an Agent Framework agent wrapped in `A2AExecutor` (package `agent-framework-a2a`) and served by the `a2a-sdk` request handler on Starlette routes, with its agent card at `/.well-known/agent-card.json` and A2A v1.0 JSON-RPC at `/`. The orchestrator discovers each card with `A2ACardResolver` and calls the agent through Agent Framework `A2AAgent`. What is local is the carriage: the HTTP requests go through `httpx.ASGITransport` to the servers inside this kernel, so no port is opened and nothing leaves your machine. Every request and response is logged. Pointing `A2AAgent` at a hosted A2A server's URL instead is the stretch challenge; its live run is pending (T24).

## Architecture

```mermaid
flowchart LR
  L[Analyst notebook] -->|agent.run| O[Orchestrator agent: Claude]
  O -->|budget middleware, Entra token| F[Claude deployment in Microsoft Foundry]
  O -->|tool: ask_sanctions_agent| C[A2AAgent clients + HTTP log]
  O -->|tool: ask_adverse_media_agent| C
  C -->|agent card + JSON-RPC over ASGI| S[A2A server: A2AExecutor, sanctions-screening agent, D03 look-alike list]
  C -->|agent card + JSON-RPC over ASGI| M[A2A server: A2AExecutor, adverse-media agent, Claude reviewer]
  M -->|Messages API, Entra token| F
```

Text equivalent: the notebook runs an orchestrator agent built with Microsoft Agent Framework on Claude in Microsoft Foundry. Its two function tools call Agent Framework `A2AAgent` clients. Each client first fetches the specialist's agent card, then sends A2A JSON-RPC requests over HTTP, carried in memory to an A2A server (the `a2a-sdk` request handler with Agent Framework `A2AExecutor`) running in the same kernel; every request and response is logged. One server hosts a deterministic sanctions-screening agent that scores the applicant against the fictional look-alike watch list; the other hosts an adverse-media agent that asks Claude to classify items in a fictional media file. Each returns an A2A task with a state and the agent's JSON result. The orchestrator writes a summary for the analyst. Model calls use an Entra ID token and pass through a budget middleware. Nothing is created in Azure.

## Prerequisites and cost ceiling

- [Setup and preflight](../00-setup/README.md) passed, with the `small` role pointing at a Claude Haiku 5.5 deployment.
- The `agent-framework` extra installed, pinned as in [notebook 45](45-agent-framework-claude.ipynb); it includes `agent-framework-a2a` and `a2a-sdk[http-server]`. Notebook 45 first is recommended: this lab reuses its client and budget middleware.
- **Cost ceiling: USD 0.07 per learner per run, enforced by three guards.** The orchestrator has `BudgetGuard(max_usd=0.05, max_requests=8)` in its chat middleware; the adverse-media reviewer has its own `BudgetGuard(max_usd=0.01, max_requests=3)` (one review in step 3, one per file in step 4), also in its chat middleware; the unsupported-parameter negative test has `BudgetGuard(max_usd=0.01, max_requests=1)`. A full run makes at most 12 model calls. Each is checked before every model call at the full `max_tokens` output.

## Data classification

All data is synthetic and classified Public. Onboarding files come from D03 `data/synthetic/kyc_onboarding.jsonl`; the watch list is D03 `aml_watchlist_lookalike.jsonl` ("Meridian Look-Alike Test List (fictional)"), and the expected screening score for Mei Lindqvist (0.92 against `WL-0002`, a false positive on date of birth) is in `aml_screening_answer_key.json`. The media file is invented in `src/fsi_workshop/a2a_kyc.py`; every outlet is marked fictional. The onboarding narratives contain synthetic identifiers (tax ids, e-mail addresses under `example.invalid`); the helper sends only name, date of birth and entity type to the agents.

## Environment variables and authentication

| Variable | Purpose | Required |
|---|---|---|
| `ANTHROPIC_FOUNDRY_RESOURCE` or `ANTHROPIC_FOUNDRY_BASE_URL` (via `config/models.yaml`) | Locates your Claude deployment | Required (one of them) |
| `AZURE_TENANT_ID` | Pins the Entra tenant for `DefaultAzureCredential` | Optional |

Authentication is Entra ID only, through `AnthropicFoundryClient` with `azure_ad_token_provider` as in notebook 45. The first cell removes every API key variable and the helper refuses to build a client while one is set.

## Minimum live path and safe stop point

Steps 1 and 2 need no model. The minimum live path is steps 1 to 4. **Safe stop point: after step 2** you have discovered both agent cards, seen the A2A JSON-RPC requests and both specialists' results without any model call.

#%% code
import os, sys, json
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_FOUNDRY_API_KEY"):
    os.environ.pop(name, None)
from importlib.metadata import version
from fsi_workshop import a2a_kyc as ak
from fsi_workshop.budget import BudgetGuard
for pkg in ("agent-framework-core", "agent-framework-anthropic", "agent-framework-a2a", "a2a-sdk"):
    print(f"{pkg:<28} {version(pkg)}")
print("protocol:", ak.PROTOCOL_NOTE)
for app_id in ("KYC-2026-4001", "KYC-2026-4003"):
    print(ak.applicant_profile(app_id))

#%% md
## Step 1: agent cards and a deterministic specialist

Start both A2A servers with the offline media reviewer first, so you can see the protocol without a model. Each server publishes an agent card: a name, a URL, and the skills it accepts. The orchestrator only ever sees the cards.

Then send one A2A message to the sanctions agent for Mei Lindqvist. The reference matcher scores her name `0.92` against `WL-0002` ("LINDQUIST, Mei"), above the `0.85` threshold, and the agent records the identifiers it compared. It does not clear the hit.

Expected output: two card lines (`sanctions-screening` with `screen-applicant`, `adverse-media` with `review-media`), the first JSON-RPC request (A2A v1.0 method `SendMessage`, one text part carrying the skill id and the minimal profile), then a `completed` task with `best_entry_id` `WL-0002`, `best_score` `0.92`, `potential_match` `True`, the line `date of birth 1993-06-26 against 1961-03-09: different`, and a disposition that says Financial Crime Compliance decides.

#%% code
offline = ak.build_network(ak.offline_media_reviewer)
probe = ak.KycRun(offline, "KYC-2026-4001")
print("\n".join(await ak.card_lines(probe)))
out = json.loads(await probe.delegate("sanctions-screening", "screen-applicant"))
first_post = next(e for e in offline.log if e["method"] == "POST")
print(first_post["url"], json.dumps(first_post["request"], indent=1)[:700])
print(out["state"], json.dumps(out["data"], indent=1))

#%% md
## Step 2: the adverse-media agent, offline

Rafael Nakamura's file has three media items. Two describe the same civil fraud allegation; the third is about a different person with the same name. The offline reviewer classifies them with fixed rules so you can see the expected shape. The server also drops any item id the reviewer invents.

Expected output: `completed`, `relevant` `['AM-301', 'AM-302']`, `AM-303` under `not_relevant`, `items_reviewed` `3`, and the HTTP log for this run: one card fetch (`GET`, this run only needs the adverse-media card) and one JSON-RPC call (`POST`), both status 200.

#%% code
offline.log.clear()
run = ak.KycRun(offline, "KYC-2026-4003")
print(await run.delegate("adverse-media", "review-media"))
for entry in offline.log:
    print(entry["method"], entry["url"], entry["status"])

#%% md
## Step 3: a Claude adverse-media agent

Swap the offline reviewer for Claude. The reviewer is an Agent Framework agent with its own budget middleware, running behind the adverse-media A2A server; the server still validates the JSON and rebuilds the result from validated fields: unknown ids are removed from the evidence lists (and reported, as rejected, in `dropped_ids`), a not-relevant reason or the summary that cites an unknown id is withheld, and extra fields are discarded. An uncited claim in a reason or the one-sentence summary cannot be checked this way, so the orchestrator relies on the ids and the analyst reads the items. It gets its own client so its budget is separate from the orchestrator's.

Expected output: `completed`, with `AM-301` and `AM-302` relevant and `AM-303` not relevant (a namesake), and a summary that says an allegation is not a finding. Claude's wording varies; the ids should not.

#%% code
from fsi_workshop import af_claude
media_client, model = af_claude.foundry_chat_client("small")
media_ledger = af_claude.RunLedger(guard=BudgetGuard(max_usd=0.01, max_requests=3, label="48-media"), spec=model)
live = ak.build_network(ak.claude_media_reviewer(media_client, media_ledger))
print(await ak.KycRun(live, "KYC-2026-4003").delegate("adverse-media", "review-media"))
print(media_ledger.guard.summary())

#%% md
## Step 4: the orchestrator delegates

The orchestrator is an Agent Framework agent on Claude. Its instructions list the two discovered agent cards, and its only tools are `ask_sanctions_agent` and `ask_adverse_media_agent`, each of which calls an `A2AAgent`. Run it on each file.

Expected output: for `KYC-2026-4001`, a summary that reports the potential match to `WL-0002` at `0.92`, the different date of birth, that Financial Crime Compliance must disposition it, and no relevant media. For `KYC-2026-4003`, no sanctions match, relevant items `[AM-301]` and `[AM-302]`, `AM-303` as a namesake, and that credible adverse media is a trigger in the supplied POL-AML-002 v4.0 s.3 text for the analyst to weigh, with the other s.3 triggers stated as not assessed. The orchestrator's instructions carry that section verbatim from the current policy version, so it does not have to guess the policy. Neither summary approves or rejects onboarding. Outcomes show both agents `completed`.

#%% code
client, model = af_claude.foundry_chat_client("small")
ledger = af_claude.RunLedger(guard=BudgetGuard(max_usd=0.05, max_requests=8, label="48"), spec=model)
for app_id in ("KYC-2026-4001", "KYC-2026-4003"):
    kyc = ak.KycRun(live, app_id)
    orchestrator = await ak.build_orchestrator(client, kyc, ledger)
    result = await orchestrator.run(f"Screen onboarding file {app_id} for the KYC analyst.")
    print(f"--- {app_id}\n{result.text}\noutcomes: {kyc.outcomes}")
print(ledger.guard.summary())

#%% md
## Failure injection: a specialist fails

Replace the media reviewer with one that returns text that is not JSON. `A2AExecutor` turns the agent's exception into an A2A task in state `failed`, and the orchestrator must say screening is incomplete instead of presenting a clean result.

Expected output: a server-side traceback logged by `A2AExecutor` for the adverse-media task, then outcomes `{'sanctions-screening': 'completed', 'adverse-media': 'failed'}` and a summary that names the adverse-media agent and says screening is incomplete.

#%% code
broken = ak.build_network(lambda profile, items: "service unavailable")
kyc = ak.KycRun(broken, "KYC-2026-4003")
result = await (await ak.build_orchestrator(client, kyc, ledger)).run("Screen onboarding file KYC-2026-4003 for the KYC analyst.")
print(result.text, "\noutcomes:", kyc.outcomes)

#%% md
## Negative test: a skill the card does not list, and an agent with no card

A caller asks the sanctions agent to "clear-hit", a skill its card does not advertise, and then calls an agent that has no A2A server. The sanctions agent refuses before doing anything, so `A2AExecutor` returns a `failed` task with the reason; the second call fails at discovery (HTTP 404 for the agent card), so no message is sent. No model is called.

Expected output: a server-side traceback logged by `A2AExecutor` (what the sanctions team's operator would see), then `failed` with a message that lists `['screen-applicant']`, then `error` with `agent card not found at http://wire-transfer.a2a.local/: AgentCardResolutionError`.

#%% code
for agent_name, skill in (("sanctions-screening", "clear-hit"), ("wire-transfer", "send")):
    out = json.loads(await probe.delegate(agent_name, skill))
    print(out["state"], "-", out["message"])

#%% md
## Negative test: a parameter Claude 5.5 rejects

The reference deployments reject `temperature` (known issue `temperature-removed-in-sdk-1x`). The framework's Anthropic provider silently drops it from `agent.run` options, so the probe from notebook 45 sends it through the SDK client the framework client holds (`client.anthropic_client`, `extra_body`). One request at `max_tokens=16`, with its own guard.

Expected output: `status 400`, with an error such as `temperature: Extra inputs are not permitted`. Live result pending (T24).

#%% code
result = await af_claude.unsupported_parameter_probe(
    client, model, BudgetGuard(max_usd=0.01, max_requests=1, label="48-400"), parameter="temperature")
print("status", result["status"], "->", result["error"])

#%% md
## Why this works

A2A separates *who can do what* (the agent card) from *how a request is carried* (JSON-RPC over HTTP). The orchestrator never imports the specialists' code: it sees two cards and two tools, so each team can change its agent behind a stable skill id. That boundary is also where the controls go. The sanctions agent is deterministic and refuses anything outside its one skill, so no prompt can make it clear a hit. The adverse-media agent treats media text as data, and the server rebuilds its result from validated fields: item ids it did not send are removed from the accepted evidence (`relevant` and `not_relevant`), and a not-relevant reason or reviewer summary that cites one is withheld, so an invented id never reaches the orchestrator as evidence; it appears only in `dropped_ids`, explicitly marked as rejected. An uncited claim in a reason or the reviewer's one-sentence summary is not caught by this check, which is why the orchestrator cites ids and the analyst reads the items. Task states make failure explicit: a `failed` task is a result the orchestrator must report, not an exception it can swallow. Change one choice and see what breaks: let the orchestrator call the watch-list matcher directly and the separation of duties between the screening team and the onboarding desk disappears; drop the id filter and the orchestrator can cite `AM-999`.

## Security and responsible-AI checkpoint

- Separation of duties is in code: the sanctions agent never dispositions (POL-AML-004 s.3), and the orchestrator's instructions forbid approving or rejecting onboarding. The analyst decides; Financial Crime Compliance dispositions potential matches.
- Only name, date of birth and entity type leave the onboarding file. Tax ids and contact details stay out of every A2A request; check the HTTP log.
- Media text is untrusted input to Claude. The reviewer is told to treat it as data, returns JSON only, and the server filters its ids. Beyond this lab, also authenticate every agent call (Entra agent identity on a networked A2A server) and sign or pin agent cards, because a forged card can redirect delegations.
- An allegation is not a finding. The summary reports allegations for a human to weigh under POL-AML-002 s.3.
- The HTTP log is an audit trail and contains personal data in a real deployment: decide where it is stored and for how long. See [responsible AI guidance](../docs/governance/responsible-ai.md).

## Knowledge check

1. The orchestrator never sees the specialists' code. What does it see, and what does it send?
2. Mei Lindqvist scores 0.92 against `WL-0002`. Why does the sanctions agent still not clear or confirm the hit?
3. What should the orchestrator do when one specialist's task is `failed`, and why is that better than an exception?

<details>
<summary>Answers</summary>

1. The agent cards (name, URL, skills), fetched from each server's `/.well-known/agent-card.json`, and the results of its two tools. Each tool sends an A2A JSON-RPC message through `A2AAgent` with a skill id and the minimal applicant profile.
2. POL-AML-004 s.3: only Financial Crime Compliance may disposition a potential match. The agent records the evidence (date of birth differs) under s.5 for them.
3. Report screening as incomplete and name the agent. A task state is an explicit, logged result the analyst sees; an exception can be caught and hidden, leaving a summary that looks clean.

</details>

## Stretch challenge (optional): the networked route

Serve the sanctions agent on a real port: change `ak.agent_url` to return `http://localhost:9999/` for it, then run `uvicorn.run(ak.a2a_app(ak.sanctions_agent()), port=9999)` in a separate terminal, and build an `A2AAgent` with `url="http://localhost:9999/"` and no custom `http_client`. Keep the delegation and task-state handling unchanged. Foundry's agent-to-agent tool and hosted A2A servers are the managed alternatives; see the references. Live run pending (T24): the networked route has not been validated in this workshop.

## Cleanup

This notebook creates no Azure resources, opens no port and writes no files. The A2A servers, the HTTP log and the ledgers live in the kernel's memory; restart the kernel to discard them. See [the cleanup inventory](../docs/delivery/cleanup.md).

## Accessibility notes

All output is plain text and JSON. Agent cards, task states and outcomes print as single lines a screen reader reads in order; nothing relies on colour. The architecture diagram has a full text equivalent above.

## References

- [Agent-to-agent tool in Foundry Agent Service](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/agent-to-agent)
- [Host an A2A server in Foundry](https://learn.microsoft.com/azure/foundry/agents/how-to/host-agent-to-agent-server)
- [Agent Framework Python, tag python-1.27.0](https://github.com/microsoft/agent-framework/tree/5aac71c017b46647006afc475825accb54694523/python): A2A samples `python/samples/02-agents/a2a` and `python/samples/04-hosting/a2a`
- [Agent2Agent (A2A) protocol](https://a2a-protocol.org/)
- [Claude in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models)
