#%% md
# 36 - Hosted agents: bring your own Claude runtime

**Duration** 40 minutes | **Tier** Deep dive | **Path** Foundry Agent Service

## What you will learn

1. A **prompt agent** is a record in your project and Foundry owns the agent loop. A **hosted agent** is your container and *you* own the loop. That single boundary explains most of what each one can and cannot do.
2. How to package, deploy, activate and invoke a hosted agent running the Anthropic Messages API against Claude on Foundry.
3. How **Anthropic Agent Skills** actually work - metadata always loaded, procedure body fetched on demand - implemented explicitly so you can see the token economics.
4. Why the Claude **Agent SDK does run** in a pip-only hosted-agent container, and what its bundled CLI costs.
5. Deployment traps involving the zip stream name, runtime-identity RBAC, skill discovery, message collection and version selection.

## Example scenario

The surveillance desk wants an analyst assistant that follows the bank's written
triage procedure exactly, grounds every claim in a system of record, and runs
inside the bank's own Foundry project under a managed identity - no API keys,
no laptop tokens.

## Before you start

Ask the facilitator to deploy both hosted-agent implementations once:

```powershell
python scripts/deploy_hosted_agent.py
```

The script deploys both containers, and each build can take several minutes.
The notebook deliberately does not delete
either hosted agent; review `docs/delivery/cleanup.md` before you finish.

#%% code
import json, os, sys, time
from pathlib import Path
from azure.core.exceptions import HttpResponseError
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from fsi_workshop.foundry_agents import (
    activate_hosted_agent, agent_name, deploy_hosted_agent, project_client,
    run_hosted_agent, wait_for_hosted_agent, zip_source,
)

SUFFIX = "hosted-analyst"
SOURCE = REPO_ROOT / "src" / "hosted_agents" / "fsi-claude-hosted"
# Second container, same example task, built on the Claude Agent SDK instead. Compared
# in section 8.
SDK_SUFFIX = "hosted-agent-sdk"
SDK_SOURCE = REPO_ROOT / "src" / "hosted_agents" / "fsi-claude-agent-sdk"
print("agent name :", agent_name(SUFFIX))
print("source dir :", SOURCE.relative_to(REPO_ROOT))
print("sdk agent  :", agent_name(SDK_SUFFIX))

#%% md
## 1. The two runtimes, and what the boundary costs

This is the decision the lab is really about. It is not "which is better".

| | Prompt agent (notebooks 34-35) | Hosted agent (this lab) |
|---|---|---|
| Who owns the agent loop | Foundry | You |
| Claude surface available | What Foundry's runtime exposes | The whole Anthropic Messages API |
| Tool execution | Foundry runs server-side tools; you run `function` calls | Entirely your process |
| Deploy time | Immediate | Minutes - a container image gets built |
| Managed-hosting compute | None | **CPU and memory are billed while a session is active, including its warm timeout window** |
| You patch | Nothing | Your container and every dependency in it |
| Debugging | Run output | Container logs |

Read the bottom three rows before you recommend this to a customer. A hosted
agent is not a free upgrade: you have taken on a container, its CVEs and a bill
that continues until the active session reaches its idle timeout. Foundry then
deprovisions the compute, and Microsoft documents no compute cost while the agent
is not serving requests.

**Use a prompt agent unless you need something it cannot do.** Then use this.

#%% md
## 2. What is in the container

Three files matter. There is no manifest inside the zip - the manifest is the
arguments to the deploy call.

`main.py` runs a real Anthropic tool-use loop. `requirements.txt` is what Foundry
pip-installs during the build. `skills/*/SKILL.md` are Anthropic-format skills.

`zip_source` also adds the shared `fsi_workshop/thinking.py` helper. The
Messages loop chooses its thinking setting from the configured model ID.
Each turn has 2,048 output tokens including thinking. The handler logs
`stop_reason` and returns a final answer only on `end_turn` with non-empty text.

#%% code
for path in sorted(SOURCE.rglob("*")):
    if path.is_file() and "__pycache__" not in path.parts:
        rel = path.relative_to(SOURCE).as_posix()
        print(f"  {rel:52s} {path.stat().st_size:>7,} bytes")

print()
print("requirements.txt:")
for line in (SOURCE / "requirements.txt").read_text(encoding="utf-8").splitlines():
    if line.strip() and not line.startswith("#"):
        print("   ", line)

archive = zip_source(SOURCE)
print(f"\nzip payload: {len(archive):,} bytes (service limit is 250 MB)")

#%% md
### Failure mode 1: the zip stream needs a name

`create_version_from_code` uploads the archive as a multipart part and takes the
part filename from the stream's `name` attribute. Pass a plain `io.BytesIO` and
the service answers:

```
bad_request: Code part filename must end with .zip.
```

which reads like a problem with your archive rather than a missing attribute.
`io.BytesIO` has no `__dict__`, so you cannot just assign `name` - it needs a
subclass. `foundry_agents._NamedZipStream` is that subclass.

#%% md
## 3. Skills: progressive disclosure, made visible

Anthropic Agent Skills are folders containing a `SKILL.md` with YAML front matter.
The contract is that the model always sees the **name and description**, and pulls
the **body** only when it decides the skill is relevant.

The Claude Agent SDK does this for you. Here it is explicit - the container puts
the descriptions in the system prompt and exposes a `load_skill` tool - because
you can then measure both halves.

#%% code
import re

total_body = 0
print("what the model sees up front (always loaded):\n")
for skill_md in sorted(SOURCE.glob("*/*/SKILL.md")):
    text = skill_md.read_text(encoding="utf-8")
    front = text.split("---")[1] if text.startswith("---") else ""
    desc = next((l.split(":", 1)[1].strip() for l in front.splitlines()
                 if l.startswith("description:")), "")
    body = text.split("---", 2)[-1].strip()
    total_body += len(body)
    print(f"  {skill_md.parent.name}")
    print(f"    {desc[:100]}...")

# ~4 chars per token is a rough but standard approximation.
meta_tokens = 60 * len(list(SOURCE.glob("*/*/SKILL.md")))
body_tokens = total_body // 4
print(f"\nmetadata in every request : ~{meta_tokens:,} tokens")
print(f"bodies if eagerly loaded  : ~{body_tokens:,} tokens")
print(f"saved per request         : ~{body_tokens - meta_tokens:,} tokens")
print()
print("That gap is the entire argument for progressive disclosure, and it grows")
print("linearly with the number of skills you install. With 2 skills it is a")
print("rounding error. With 40 it is the difference between a viable system and")
print("one that spends its context window on procedures it did not need.")

#%% md
## 4. Deploy

`remote_build` means Foundry pip-installs `requirements.txt` and builds a
container image. **This takes minutes, not seconds.** A short timeout here makes
a working deploy look broken.

The cell below is idempotent in the sense that re-running it creates a *new
version* of the same agent rather than a second agent. Nothing is deleted.

#%% code
# Set to True to deploy from the notebook. It is False by default because the
# build takes several minutes and a room of delegates all triggering container
# builds at once is a poor use of a lab slot. The recommended path is:
#
#     python scripts/deploy_hosted_agent.py
#
# run once by the facilitator before the session, then explore the result below.
DEPLOY_FROM_NOTEBOOK = False

if DEPLOY_FROM_NOTEBOOK:
    with project_client() as p:
        version = deploy_hosted_agent(
            SUFFIX, SOURCE, model_role="sonnet",
            cpu="1", memory="2Gi", runtime="python_3_13",
            description="FSI analyst - Claude Messages API loop with Agent Skills.",
            client=p,
        )
        print("created version", version.version)
        final = wait_for_hosted_agent(SUFFIX, version.version, client=p)
        print("build state:", getattr(final, "provisioning_state", "unknown"))
        activate_hosted_agent(SUFFIX, version.version, client=p)
        print("traffic routed to", version.version)
else:
    print("Skipped. Run `python scripts/deploy_hosted_agent.py` instead.")

#%% md
### Failure mode 2: version selection differs between resource types

A newly deployed hosted agent **does** serve traffic - Foundry sets a default rule
of `@latest` at 100%. Measured, not assumed: read the rule below immediately after
a first deploy and it says `agent_version='@latest'`.

That is worth stating because the *toolbox* in notebook 35 behaves the opposite way -
`create_version()` leaves `default_version` alone, so an edited toolbox silently
keeps serving the old version. Two version-selection mechanisms on the same
platform with opposite defaults is exactly the sort of thing that costs an
afternoon.

`activate_hosted_agent()` exists for when you want to **pin** rather than follow
latest: holding on version 3 while 4 builds, or splitting 90/10 for a canary.

Both defaults have a real cost. `@latest` means a deploy goes live the moment it
builds, with no gate. A pinned rule means a successful build serves nobody until
somebody remembers to move the pin.

#%% code
with project_client() as p:
    agent = p.agents.get(agent_name=agent_name(SUFFIX))
    endpoint = getattr(agent, "agent_endpoint", None)
    selector = getattr(endpoint, "version_selector", None) if endpoint else None
    rules = getattr(selector, "version_selection_rules", None) or []

    print("versions:")
    for v in p.agents.list_versions(agent_name=agent_name(SUFFIX)):
        # `status` is an enum. str() on it gives "AgentVersionStatus.ACTIVE", so a
        # poll loop comparing against "active" waits forever on a finished build.
        raw = getattr(v, "status", "")
        print(f"  {v.version}: {getattr(raw, 'value', raw)}")

    print("\ntraffic:")
    for r in rules or [None]:
        if r is None:
            print("  NONE - no version is being served.")
        else:
            print(f"  version {getattr(r, 'agent_version', '?')} "
                  f"-> {getattr(r, 'traffic_percentage', '?')}%")

#%% md
### Failure mode 3: two causes of a bare 500

An agent can reach `status: active` while every invocation returns:

```
500 - {'error': {'message': 'internal server error', 'type': 'server_error'}}
```

The verified causes were:

**1. A missing async transport.** `azure-identity` does not declare `aiohttp`, but
`azure.identity.aio` needs an async transport that `azure-core` only provides when
`aiohttp` is installed. The container built cleanly, started cleanly, and failed on
the first token acquisition. It is pinned explicitly in `requirements.txt` with a
comment saying why, because it looks removable.

**2. No data-plane role for the agent identity.** Foundry creates a dedicated Entra
identity per hosted agent - that is what lets the container authenticate with no
key. It does **not** get access to your model endpoint automatically. Until someone
assigns a role, `DefaultAzureCredential` inside the container succeeds and the
Anthropic call it authenticates returns 401.

#%% code
from fsi_workshop.foundry_agents import hosted_agent_identity

with project_client() as p:
    versions = sorted(
        (v.version for v in p.agents.list_versions(agent_name=agent_name(SUFFIX))),
        key=lambda s: int(s) if s.isdigit() else 0,
    )
    identity = hosted_agent_identity(SUFFIX, versions[-1], client=p)

print("container managed identity:")
for k, v in identity.items():
    print(f"  {k}: {v}")

print("""
This principal needs a data-plane role on the AI resource before the container
can call Claude. One assignment, once per agent:

  az role assignment create \\
    --assignee-object-id <principal_id> \\
    --assignee-principal-type ServicePrincipal \\
    --role "Cognitive Services User" \\
    --scope $(az cognitiveservices account show -n <account> -g <rg> --query id -o tsv)

Debugging this from the outside is genuinely hard - the 500 says nothing. Container
logs come from agents.get_session_log_stream(agent_name, version, session_id), but
it is a LIVE stream that blocks, so run it in a separate process from the invoke or
you will sit and watch a cell that never returns.""")

#%% md
## 5. Invoke it

Note the difference from a prompt agent. A hosted agent gets its **own bound
client** via `get_openai_client(agent_name=...)`, which targets
`/agents/{name}/endpoint/protocols/openai/responses`.

It does *not* use the `agent_reference` extra_body that prompt agents use - that
is the shared project route and it will not find a hosted agent. Mixing these up
produces a 404 that looks like the agent was never deployed.

#%% code
question = "Review customer CUS-8890 for suspicious activity and give me your decision."
print("Q:", question)
print("\nFirst call after an idle period includes a cold start. Be patient.\n")

start = time.perf_counter()
answer = run_hosted_agent(SUFFIX, question)
elapsed = time.perf_counter() - start

print(answer)
print(f"\n[{elapsed:.1f}s]")

#%% md
## 6. Did the skill actually fire?

An answer coming back proves the container is alive. It does not prove the skill
was used - and a hosted agent that ignores its skills is exactly the failure you
would not notice in a demo.

The check is structural: the `transaction-surveillance` skill mandates a specific
output shape. If those markers are absent, progressive disclosure did not happen.

#%% code
markers = ["CUSTOMER:", "BASELINE:", "REVIEWED:", "FINDINGS:", "DECISION:", "GAPS:"]
present = [m for m in markers if m in answer]

for m in markers:
    print(f"  {'yes' if m in answer else 'NO '}  {m}")

print()
if len(present) >= 4:
    print(f"Skill applied: {len(present)}/{len(markers)} markers present.")
    print("The model loaded the procedure body and followed it.")
else:
    print(f"Skill NOT applied: only {len(present)}/{len(markers)} markers.")
    print("The model answered from general knowledge. Check the container logs -")
    print("a load_skill tool_use should appear there.")

#%% md
## 7. Ask something that should pick the *other* skill

Progressive disclosure only earns its keep if the model routes correctly. Same
agent, same tools, different procedure - and the output format should change.

#%% code
credit_q = ("CUS-4471 has applied for a working capital facility. "
            "Draft the credit memo.")
print("Q:", credit_q, "\n")

credit_answer = run_hosted_agent(SUFFIX, credit_q)
print(credit_answer)

print()
credit_markers = ["BORROWER:", "RECOMMENDATION:", "RISK FACTORS:", "BASIS:"]
hit = [m for m in credit_markers if m in credit_answer]
print(f"credit-memo markers: {len(hit)}/{len(credit_markers)} -> {hit}")
print(f"leaked surveillance format: {'YES - routing problem' if 'DECISION:' in credit_answer else 'no'}")

#%% md
## 8. Claude Agent SDK bundled CLI discovery

The Agent SDK runs in a `remote_build` container without Node. Although the
transport module lists `shutil.which("claude")`, `~/.npm-global/bin/claude` and
`~/node_modules/.bin/claude`, those npm locations are fallback paths. The wheel ships a
self-contained `claude` binary inside the package and prefers it. No Node, no npm,
no install step. The cell below measures it in your own venv.

#%% code
from importlib.metadata import version as _pkg_version

try:
    import claude_agent_sdk as _agent_sdk
    sdk_pkg = Path(_agent_sdk.__file__).resolve().parent
except ImportError:
    sdk_pkg = None
bundled = (
    list((sdk_pkg / "_bundled").glob("claude*"))
    if sdk_pkg is not None and (sdk_pkg / "_bundled").exists()
    else []
)

if bundled:
    print(f"claude-agent-sdk {_pkg_version('claude-agent-sdk')} ships its own CLI:")
    for exe in bundled:
        print(f"  _bundled/{exe.name}  {exe.stat().st_size:,} bytes")
    print()
    print("That is the whole harness in the wheel. pip install is sufficient.")
else:
    print("claude-agent-sdk not installed in this venv - skipping the measurement.")

print()
print("Corroborating evidence: the official Foundry hosted-agent")
print("sample at foundry-samples/samples/python/hosted-agents/bring-your-own/")
print("invocations/claude-agent-sdk uses runtime python_3_13 and lists")
print("claude-agent-sdk in requirements.txt with no Node step anywhere.")

#%% md
### Three silent deployment failure modes

Hosted deployment crosses three configuration boundaries that can return
non-diagnostic failures. Check each boundary explicitly.

**1. RBAC on the wrong resource.** The agent's identity needs a data-plane role on
the AI account. The obvious command picks the wrong one:

```powershell
az cognitiveservices account list -g <rg> --query "[0].id" -o tsv   # WRONG
```

A resource group often holds more than one Cognitive Services account. `[0]` is
whichever sorts first, not the one behind your project endpoint. Match the account
name to the host in `FOUNDRY_PROJECT_ENDPOINT` instead. The symptom is a bare
`500` on invoke, minutes after a deploy that reported `active`. The official sample
asks for **`Foundry User` at account scope**; `Cognitive Services User` on the
right account also worked here. Account scope is the part people miss - project
scope alone is not enough for model inference.

**2. Skills in the wrong directory.** Project skills are discovered at
`.claude/skills/<name>/SKILL.md`. A plain `skills/` directory is **not scanned**.
This one is nasty: the container starts, the tools work, and the model produces a
confident answer - while every `Skill` call returns `Unknown skill`. In this build
Claude happened to volunteer that the registry was empty. It is not obliged to.

**3. Collecting the wrong messages.** The SDK stream carries tool results as
`UserMessage`, and a `Skill` call returns the **entire SKILL.md body** that way.
Concatenating every text block dumps the whole procedure into the reply. It passed
a naive format check with 6/6 markers while being unusable. Filter to
`AssistantMessage`, or read `ResultMessage.result`.

The shared lesson: every one of these produced plausible output or a generic error.
That is why the smoke test in `scripts/deploy_hosted_agent.py` asserts on the
mandated output format **and** on the absence of skill-body text, rather than on
HTTP 200.

### Which container should a customer build?

Both are deployed in your project. Same job, same skills, different layer:

| | `messages` container | `sdk` container |
|---|---|---|
| Tool loop | you write it | harness owns it |
| Skill loading | you implement disclosure | `skills="all"` |
| Visible steps | every one | inside the harness |
| Image size | small | +250 MB bundled CLI |
| Extra deps | `anthropic` | `claude-agent-sdk` |

REJECTED: standardising on the Messages API container, because re-implementing
progressive disclosure and the tool loop per project is real code to own for no
gain once the behaviour is not being taught.

REJECTED: standardising on the Agent SDK container, because when the harness makes
an unexpected choice you now debug someone else's loop, and the 250 MB payload is
a genuine cost on cold starts.

Use the Messages API when you need to see or constrain each step - regulated review
paths where "why did it call that tool" has to be answerable. Use the Agent SDK when
the loop is not the interesting part and you want skills, permissions and
multi-turn handling for free.

#%% code
print("Hosted-agent availability in this project:\n")
deployed = {}
with project_client() as p:
    for suffix, label in ((SUFFIX, "Messages API"), (SDK_SUFFIX, "Claude Agent SDK")):
        name = agent_name(suffix)
        try:
            versions = list(p.agents.list_versions(agent_name=name))
            deployed[suffix] = bool(versions)
            states = ", ".join(
                f"{v.version}:{getattr(getattr(v, 'status', ''), 'value', '?')}"
                for v in versions
            )
            print(f"  {name:<30} {label:<18} versions {states}")
        except HttpResponseError as exc:
            if exc.status_code != 404:
                raise
            deployed[suffix] = False
            print(f"  {name:<30} {label:<18} not deployed (HTTP 404)")

#%% md
### Same question, both containers

The point of the comparison is that the *answer* should be equivalent while the
code that produced it is not. Run the identical surveillance query against the
Agent SDK container and compare it with section 6's output.

#%% code
sdk_q = "Review customer CUS-8890 for suspicious activity and give me your decision."
if not deployed.get(SDK_SUFFIX):
    print(
        "Claude Agent SDK container is not deployed. Ask the facilitator to run "
        "`python scripts/deploy_hosted_agent.py --agent sdk`, then re-run sections 8 and 9."
    )
else:
    sdk_answer = run_hosted_agent(SDK_SUFFIX, sdk_q)
    print(sdk_answer[:1800])

    print("\n" + "-" * 70)
    markers = ["CUSTOMER:", "BASELINE:", "REVIEWED:", "FINDINGS:", "DECISION:", "GAPS:"]
    hit = [m for m in markers if m in sdk_answer]
    print(f"skill markers: {len(hit)}/{len(markers)}")
    # Failure mode 3 again: a reply that scores 6/6 but contains the SKILL.md body is the
    # skill being echoed, not applied.
    leak = "a clean negative is a finding" in sdk_answer
    print(f"skill body leaked into reply: {'YES - see failure mode 3' if leak else 'no'}")

#%% md
## 9. What you actually built

Two containers in your Foundry project, each of which:

- calls Claude through the Foundry Anthropic endpoint using **its own managed
  identity**, minting a fresh token per request - not a static token pasted into
  an environment variable that dies after an hour
- runs a real Anthropic tool-use loop, with tool execution inside your trust
  boundary
- loads domain procedures on demand from versioned skill files

One writes that loop by hand; the other lets the Claude Agent SDK own it.

**Operational trade-offs**, in the order a customer will encounter them:

1. **It adds an active-session compute meter.** CPU and memory are billed while the
   sandbox serves a session, including the warm period after each request. The idle
   timeout is configurable from 5-60 minutes and defaults to 15. After that timeout,
   Foundry deprovisions compute and documents no cost while the agent is not serving.
2. **You own the container.** Every dependency in `requirements.txt` is now yours
   to patch.
3. **Deploys take minutes.** Iterating on a prompt agent is seconds.
4. **Failures surface late and vaguely.** A missing dependency or an unassigned
   identity role does not fail at deploy - it returns a bare `500` on first invoke,
   minutes later, with no hint which of the two it was.

None of these make hosted agents wrong. They make them a deliberate choice.

**What changed for this release**

- The Messages API container pins `azure-ai-agentserver-responses` 2.4.0 with
  `azure-ai-agentserver-core` 2.3.0 (core 2.3 needs responses 2.4 or later, so
  upgrade them together) and `anthropic` 2.18 through `AsyncAnthropicFoundry`
  with `azure_ad_token_provider`.
- `azd ai agent` is an alternative deploy path for the same container folder. This
  notebook keeps `create_version_from_code` so each step stays visible in Python.
- **Foundry Guardrails don't cover Claude model deployments, but a hosted agent can
  carry a `rai_config` (preview).** Probed on 2026-12-15 on a Claude Haiku 5.5 hosted
  agent: with `Microsoft.DefaultV2` attached, a benign prompt reached Claude and a
  jailbreak-pattern prompt was blocked at input with HTTP 400 `content_filter`; a
  nonexistent policy name was rejected at deploy time rather than failing open
  (`docs/probes/2026-12-15-hosted-rai-config.md`). Learn documents that a policy
  without `invocations_moderation` is inert on the `invocations` protocol; that case
  was not probed because this container exposes only `responses`. Keep the
  app-layer controls from notebooks 26-29 either way.

### Cleanup

This workshop never deletes agents - see `docs/delivery/cleanup.md`. The hosted
agent versions remain registered for inspection, but idle sessions do not incur
compute after Foundry deprovisions them. The runbook explains how to inventory
them and, only when the owner chooses, remove them manually.
