# Threat model

This is a threat model for **the workshop as built**, not a template for your PoC.
It names the trust boundaries that actually exist in this repository, the attacks
that are realistic against them, and - the part most threat models skip - which
of those attacks this repository does **not** defend against.

It is written for the customer architect who asks "what did you actually think
about" after a lab, and for the facilitator who has to answer with evidence.

Scope: the setup material and notebooks 01-36 as they run against a Foundry project. Out of scope: your
tenant's network, your identity governance, and any system you connect after the
workshop ends.

REJECTED: a generic STRIDE table per component, because the output is a matrix
nobody reads and every cell says "use TLS". The threats below are the ones that
have a plausible path through *this* code.

---

## 1. Trust boundaries

There are five, and they are not equally well defended.

```mermaid
flowchart TB
  subgraph L["1. Learner machine"]
    NB["Notebook + venv"]
    ENV[".env, config/models.yaml"]
  end
  subgraph F["2. Foundry project (shared)"]
    EP["Model endpoint"]
    AG["Prompt agents"]
    TB["Toolbox / MCP"]
  end
  subgraph C["3. Hosted agent container (notebook 36)"]
    APP["main.py"]
    SK["SKILL.md on disk"]
    TL["Domain tools"]
  end
  subgraph D["4. Data the model reads"]
    SYN["Synthetic workshop datasets"]
    RET["Retrieved / uploaded content"]
  end
  ID["5. Identity plane<br/>Entra, managed identities, RBAC"]

  NB -->|Entra token| EP
  NB --> AG
  AG --> TB
  EP --> C
  APP --> TL
  APP --> SK
  TL --> SYN
  RET --> EP
  ID -.governs.-> F
  ID -.governs.-> C
```

The boundary people forget is **4**. Content the model reads is untrusted input
even when it came from your own database, because somebody put it there.

---

## 2. Threats that are real here

### T1 - Prompt injection via retrieved or uploaded content

**Path.** Notebooks 14-17 and 26-29, and both hosted agents, place text into the context that
the learner did not write. A crafted complaint, PDF or retrieved chunk can carry
instructions. Claude does not reliably distinguish data from instruction.

**Impact here.** Bounded but not zero. The hosted agents have only read-only
lookups, so the worst case is a wrong triage decision or exfiltration of other
synthetic records into the reply. In a customer system with a write-capable tool,
the same injection is a transaction.

**Mitigated by.** Notebooks 26-29 teach injection as an executable negative test rather
than a warning. `src/fsi_workshop/guardrails.py` runs app-layer input and output
checks. Tools are read-only and enumerated in `allowed_tools`.

**Not mitigated.** Direct Claude model calls have no built-in deployment-time
content filtering. Foundry now documents preview guardrails for hosted agents,
but the reference hosted agents do not attach one. See `responsible-ai.md`.

### T2 - The tool allow-list is the only thing standing between the agent and the world

**Path.** The Agent SDK container in notebook 36 runs with `permission_mode="dontAsk"`.
That is correct for an unattended container - there is no human at a terminal to
approve a call - and it means every tool the harness can see, it can call.

**Impact.** If someone adds `Bash`, file write, or an outbound HTTP tool to
`allowed_tools`, prompt injection escalates from "wrong answer" to "arbitrary
action", and the container holds a managed identity with a data-plane role.

**Mitigated by.** `allowed_tools` lists exactly two read-only domain lookups. No
shell, no file write, no network tool. Notebook 36 section 10 states this explicitly so
the reader knows which line is load-bearing.

**Not mitigated.** Nothing prevents a delegate from widening the list. This is a
review discipline, not a control.

### T3 - Skills are executable policy, and they are files

**Path.** A `SKILL.md` is a procedure the model follows. Whoever can write to
`.claude/skills/` or the container image can change how the agent triages
financial crime, and the change looks like a documentation edit in review.

**Impact.** A surveillance procedure amended to omit a typology, or a credit memo
procedure that suppresses a `GAPS:` section, degrades the control silently. The
output still looks well-formed - that is what makes it dangerous.

**Mitigated by.** Skills are versioned in the repository and ship inside the
container image, so a change is a code change with a diff. The deploy smoke test
asserts the mandated output markers are present.

**Not mitigated.** No signing, no approval workflow, no test that the *content* of
a procedure is correct. The smoke test checks format, not judgement. Section 14 of
notebook 36 says so in those words.

### T4 - Silent failure presented as a confident answer

**Path.** This workshop directly reproduces the threat. Skills placed at
`skills/` instead of `.claude/skills/` load nothing; every `Skill` call returns
`Unknown skill`; the model answers from general knowledge in a plausible format.
No error is raised anywhere.

**Impact.** A governance control that is not running, reporting output that looks like
it is. This is worse than an outage, because an outage is noticed.

**Mitigated by.** Notebook 36 injects this as failure 9.2 and negative-tests it. The
deploy smoke test asserts skill-specific markers, and separately asserts the
absence of leaked `SKILL.md` body text - because a marker-only check passes while
the agent is broken in the other direction (failure 9.3).

**Not mitigated.** There is no runtime assertion inside the container that a skill
actually loaded. A customer build should add one.

### T5 - Over-broad or misplaced RBAC on the agent identity

**Path.** Each hosted agent gets its own managed identity requiring a data-plane
role on the AI account. The natural shortcut - grant broadly, or grant at
subscription scope - works immediately and is never revisited.

**Impact.** A container that can reach more of the estate than its job needs. The
inverse also bit us: the role was assigned to the *wrong* Cognitive Services
account in the same resource group, producing a bare 500 with no diagnostic.

**Mitigated by.** Notebook 36 step 3 scopes the assignment to a single account and
names the failure. `cleanup.md` flags that deleting an agent may leave an orphaned
role assignment and gives the command to check.

**Not mitigated.** Nothing enforces least privilege. The reference deployment
grants two roles, and the minimum sufficient role has not been isolated. Treat
that as a required least-privilege validation item before a customer PoC.

### T6 - Credential leakage through the wrong precedence

**Path.** `ANTHROPIC_FOUNDRY_AUTH_TOKEN` and `ANTHROPIC_FOUNDRY_API_KEY` take
**precedence** over the Azure credential chain in the Anthropic SDK. A stray value
silently redirects traffic while everything still appears to work.

**Impact.** A learner believes they are exercising keyless Entra auth and are not.
Worse in a customer environment, where the stray key may point at a
non-approved endpoint outside the tenant's data boundary.

**Mitigated by.** Preflight **fails** - not warns - on a non-empty value. There is
no API key in `.env.example`. The reference resource sets `disableLocalAuth: true`
so keys are rejected at the platform. Labs pass a refreshing token provider rather
than a captured token string.

### T7 - Shared project cross-contamination

**Path.** The Foundry project is shared. Agents, toolboxes and skills from other
people live in it. Session logs are readable by anyone with project access, and
they contain request content.

**Impact.** Real customer data pasted into a lab becomes visible to every project
member and persists in logs.

**Mitigated by.** All data is synthetic. `data-handling.md` states the rule
plainly. Notebook 36 section 5 repeats it specifically because hosted agent logs are
more exposed than a notebook's stdout.

**Not mitigated.** Nothing technically prevents a delegate pasting real data. It
is a stated rule with no enforcement.

### T8 - Teardown that deletes someone else's work

**Path.** The obvious cleanup is a loop over agents matching a name prefix. In a
shared project, one typo in the prefix deletes another team's agents.

**Mitigated by.** Nothing in this repository deletes anything, and
`tests/contract/test_no_delete_policy.py` fails the build if a delete call is
committed. Removal commands live in `cleanup.md` for a human to run after reading
an inventory.

**Accepted cost.** Artefacts accumulate. Invoking either hosted agent used by
notebook 36 adds CPU and memory charges until its session reaches the configured
idle timeout; registered agents do not consume compute indefinitely. That trade
and the retention decision are stated in `cleanup.md` rather than hidden.

---

## 3. Threats deliberately out of scope

Naming these is the point of the section. Silence reads as coverage.

| Threat | Why out of scope here |
| --- | --- |
| Model extraction / weight theft | Not applicable to a hosted API consumer |
| Denial of service against the deployment | A class saturating RPM, ITPM, or OTPM is a capacity problem, handled in the facilitator guide, not an adversary |
| Supply-chain compromise of a pinned dependency | Pins reduce drift, not compromise. CI (`.github/workflows/validate.yml`) runs `pip-audit` against the OSV database for `requirements/workshop.txt` and `requirements/governance.txt`, which catches *known, published* vulnerabilities in pinned versions. It cannot detect a malicious or compromised release that has no advisory yet, and there is no SBOM and no signature or provenance verification |
| Container escape from the Foundry sandbox | Microsoft platform boundary; require the applicable service security documentation and contract review |
| Insider threat with project-owner rights | Someone with owner rights can do anything described above by design |
| Network interception | TLS is assumed; no certificate pinning, no inspection of the platform's transport |
| Multi-tenant isolation within Foundry | Microsoft platform responsibility; require Microsoft security and compliance evidence for customer use |
| Jailbreaks that produce harmful content | notebooks 26-29 test injection, not the full harmful-content surface. No red-team suite ships here |

---

## 4. What would change for a customer build

The workshop's threat posture leans on two properties a real system will not have:
everything is read-only, and everything is synthetic. Remove either and the model
above understates the risk substantially.

Before a PoC handles real data or gains a write-capable tool:

1. **Re-run this model with the write tool in it.** T1 and T2 change severity
   completely. Approval gates and maker-checker separation move from
   `src/fsi_workshop/approvals.py` as a teaching example to a hard requirement.
2. **Add a runtime skill-load assertion.** T4 is invisible without one.
3. **Establish least privilege deliberately.** Do not inherit the workshop's
   "grant both roles and move on".
4. **Implement the applicable content-safety controls.** Direct Claude calls need
   application-layer checks. Hosted agents should attach and acceptance-test a
   Foundry guardrail in addition to application controls.
5. **Decide who owns deleting the hosted agents.** A name, not a reminder.

---

## 5. Related documents

| Topic | Document |
| --- | --- |
| What the repo does and does not claim about safety | [responsible-ai.md](responsible-ai.md) |
| Data classification and the no-real-data rule | [data-handling.md](data-handling.md) |
| Residency questions from a risk team | [claude-residency-one-pager.md](claude-residency-one-pager.md) |
| Why there is no API key anywhere | [authentication.md](../authentication.md) |
| Identity and network design | [architecture.md](../architecture.md) |
| What accumulates and how to remove it | [../delivery/cleanup.md](../delivery/cleanup.md) |
| Recorded defects with expiry dates | [../../config/known-issues.yaml](../../config/known-issues.yaml) |
| Injection as an executable test | [notebooks 26-29](../../07-safety-and-evaluation/README.md) |
| Container, skills and identity threats in practice | [notebook 36](../../09-foundry-agent-service/README.md) |

Last reviewed: 2026-08-31, against the repository as built and the two hosted
agents deployed to the reference project.
