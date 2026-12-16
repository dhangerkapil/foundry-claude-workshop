# Facilitator guide

Operational runbook for whoever delivers this workshop. Read the whole document before your first delivery.

---

## Pre-event checklist

### T-14 days

- [ ] Confirm the Azure subscription is not a Free Trial. Free Trial subscriptions have zero quota for Claude models. There is no workaround - you need a paid subscription.
- [ ] Confirm that `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-opus-5-5` deployments exist in the Foundry resource and show the hosting type you planned (`fsi-workshop preflight` reports it).
- [ ] Confirm your class size against the capacity limits below. If your class exceeds the safe size for synchronised execution on the `small` role, raise a quota increase request now. Quota increases take time and may be refused. Do not leave this to T-2.
- [ ] Confirm that Entra role assignments (at minimum `Cognitive Services User` on the Foundry resource) are in place or have been requested for all learner accounts.
- [ ] Confirm that the learner accounts can sign in to the Azure portal and run `az login` from a laptop.

### T-7 days

- [ ] Send learners the prerequisites list (Python 3.13 recommended, uv 0.13.13, VS Code or equivalent, Azure CLI, Git, a browser with access to the Azure portal). Python 3.11–3.14 is supported; red teaming requires a version below 3.14.
- [ ] Send the repo link: https://github.com/dhangerkapil/foundry-claude-workshop.
- [ ] Ask learners to sync the locked workshop environment and **activate it** before the event, so install time does not eat into lab time:

  ```
  uv sync --locked --python 3.13 --all-extras
  python -S scripts/check_pth.py --venv .venv
  .venv\Scripts\activate       # Windows; source .venv/bin/activate on macOS/Linux
  ```

  The default `dev` group contains checks; `--all-extras` also installs the notebook kernel and lab SDKs. Have learners select `.venv` as the VS Code interpreter and notebook kernel. For corporate mirrors, send the [hashed pip fallback](../../requirements/README.md).
- [ ] Warn learners that `agent-sdk` pulls a **240 MB** download: `claude-agent-sdk` ships a bundled Claude Code binary (`_bundled/claude.exe` on Windows, 239 MB of the total). On venue wifi, thirty people fetching that simultaneously is its own outage. This is the single strongest reason the install happens at T-7 and not at T-0.
- [ ] Confirm captions will be available (Teams auto-captions, Zoom captions, or a CART operator).

### T-2 days

- [ ] Run `fsi-workshop preflight --class-size <n>` yourself from the venue network (or the learner network if it differs from yours). Fix every failure before the event. A failure here is a blocker.
- [ ] Confirm the Foundry endpoint is reachable from behind the customer's corporate proxy. Some proxies block non-standard ports or require explicit allow-listing of `*.services.ai.azure.com`.
- [ ] Confirm `az` is on PATH in a freshly opened terminal. Corporate machine images sometimes have `az` only in specific shells.
- [ ] Check whether any learner has `ANTHROPIC_API_KEY` set in their environment from another project. This variable, if present, overrides the Foundry endpoint configuration and causes confusing errors. Add this to the T-0 briefing.

### T-1 day

- [ ] Do a full dry-run of the golden path yourself, alone, in the room or on the connection you will use. Note the actual elapsed time for each segment.
- [ ] Check the compatibility matrix (`docs/compatibility.md`) for any changes since you last ran the labs.
- [ ] Read [`config/known-issues.yaml`](../../config/known-issues.yaml) end to end. Check `meta.last_reviewed` first: if it is older than `review_cadence_days`, revalidate every applicable entry before delivery. Any entry with `severity: blocking` that affects a lab you are delivering is a stop/go item - either its `workaround` is tested and in your notes, or you drop the lab.
- [ ] Purge any deleted Foundry account today, not tomorrow. Soft-delete holds the TPM quota for up to 48 hours, so a teardown done on the morning of the event will still be holding your capacity when the room arrives. See the `quota-held-48h-after-delete` entry.

### T-0 (day of delivery)

- [ ] Arrive early. Open the repo, open a terminal, confirm `az account show` returns the right subscription.
- [ ] Confirm captions are on before learners join.
- [ ] Confirm screen sharing is readable on all displays (font size, contrast).
- [ ] Post the repo link and the preflight command in the chat before starting.
- [ ] Ask learners to check for `ANTHROPIC_API_KEY` in their environment and unset it if present.

### T+1 (after delivery)

- [ ] **Inventory the delivery.** If notebooks 34-36 were run, prompt agents, legacy-assistant probes, and hosted-agent versions remain registered. Registration is not the same as an idle bill: hosted CPU and memory are charged only while sessions are active, and Foundry deprovisions compute after the configured idle timeout (15 minutes by default). Work through [`docs/delivery/cleanup.md`](../delivery/cleanup.md) end to end; it has the full inventory and the no-delete policy that governs any manual removal. Expect `fsi-nb34-*` and `fsi-nb35-*` from this delivery, plus possible `fsi-lab22-*` / `fsi-lab23-*` agents from the old numbering. Nothing deletes them automatically, by design.
- [ ] **Purge, do not just delete.** Soft-delete holds the TPM quota for up to 48 hours, so a deleted-but-unpurged Foundry account will still be holding capacity at the next delivery. See the purge steps in `docs/delivery/cleanup.md`.
- [ ] Collect the feedback forms while people still remember the day. See [`feedback-form.md`](feedback-form.md).

---

## Capacity planning

This section is blunt because the capacity constraint is the single most common cause of a failed delivery.

### The arithmetic

Reference deployments (default pay-as-you-go quota for the 5.x models; quota is
subscription-wide per model and version, so other workloads in the same subscription share it):

| Model | RPM | Input tokens per minute | Output tokens per minute |
|-------|----:|------------------------:|-------------------------:|
| `claude-haiku-5-5` (role `small`) | 40 | 40,000 | 8,000 |
| `claude-sonnet-5-5` | 40 | 40,000 | 8,000 |
| `claude-opus-5-5` | 40 | 40,000 | 8,000 |

Assume an average of 2,500 uncached input tokens and 500 output tokens per request (system
prompt plus a realistic domain prompt). Assume 80 percent of learners run the same cell within a
60-second window, which is realistic when a facilitator says "run this cell now".

For any one of these deployments:

- 80% of 12 learners = 10 concurrent requests
- 10 requests x 2,500 uncached input tokens = 25,000 ITPM needed: 62% of 40,000
- 10 requests x 500 output tokens = 5,000 OTPM needed: 62% of 8,000
- Result: acceptable headroom for a class of 12; at about 20 learners either limit is reached
  and **the class will hit 429 errors**

For this one-large-request-per-learner profile, ITPM binds before RPM. That is
workload-specific: small frequent calls can hit RPM first, and long generations
must also be sized against the subscription tier's independent OTPM limit.

### The Agent SDK breaks this arithmetic entirely

The numbers above assume a Messages API request of about 2,500 tokens. The Claude Agent SDK does not behave like that. Its cold and warm costs differ by a factor of fifteen, so capacity planning must model both rather than extrapolate from a single measurement.

History: the token counts below were read out of executed notebooks on the earlier line-up (`claude-sonnet-5` and `claude-opus-5`, Hosted on Azure, 2026-08-30); re-measure on 5.5 in T24. The "measured cost" column is what those runs billed at the earlier prices. The last column re-prices the same input-side tokens at the Claude 5.5 list prices in `config/models.example.yaml` (Opus 5.5 $4/$20, Sonnet 5.5 $2/$10 per million, cache write 1.25x, Opus cache read $0.20); output tokens were not recorded per row, so add them on top.

#### Historical measurements and price-only projections (2026-08-30)

| Path | Earlier deployment | Uncached input | Cache write | Cache read | Measured cost (earlier prices) | Input-side cost at 5.5 prices |
|------|-----------|---------------:|------------:|-----------:|-----:|-----:|
| Messages API (notebooks 02-05) | sonnet-5 | ~300 | 0 | 0 | ~$0.001 | ~$0.0006 (Sonnet 5.5) |
| Agent SDK, **cold** session | sonnet-5 | 2,452 | 29,877 | 0 | $0.0800 | $0.0796 (Sonnet 5.5) |
| Agent SDK, **cold** session | opus-5 | 2 | 17,742 | 0 | $0.1123 | **$0.0887** (Opus 5.5) |
| Agent SDK, **warm** session, same working directory | opus-5 | 2 | 0 | 17,742 | $0.0101 | **$0.0036** (Opus 5.5) |

#### Current session planning

The Claude Code harness ships a large system prompt and tool schema on every cold session. On the next session in the same working directory that same harness arrives as a cache read.

**What this means for your room.** The cold start is the one every learner hits first, and it writes 18,000 to 30,000 tokens of uncached input depending on configuration. Twelve learners starting in unison is roughly 210,000 to 360,000 input tokens inside one minute. Against the 40,000 ITPM subscription default that every 5.5 model starts with, it will fail. Plan the wave against the ITPM that preflight reports for each of your deployments, not against the default: allocations differ per deployment (the reference environment, queried 2026-12-14, reported Sonnet 5.5 at 500,000, Opus 5.5 at 157,000 and Haiku 5.5 at 50,000 ITPM; see `docs/architecture.md`). After the first start, the same learner's next sessions bill 2 tokens of uncached input, so the second and third exercises in the same lab are close to free.

Note the Opus cold start costs **more** than the Sonnet one while sending **fewer** tokens, because Opus 5.5 is priced at $4/$20 per million against Sonnet 5.5's $2/$10. Choose the Agent SDK model for the task's quality needs, and choose the wave size from the capacity preflight reports; the two are separate decisions.

**Capacity boundaries.** All cache measurements used one identity in one working
directory, so plan as though every learner pays an independent cold start.
Microsoft documents that cache reads do not count toward ITPM, but a warm
session is not quota-free: every invocation still uses RPM and its generated
tokens count toward OTPM.

Also note the cache is short: every run reported `ephemeral_5m_input_tokens`. **A coffee break makes the whole room cold again.** Budget one cold start per learner per lab segment, not per day.

What to do, in order of preference:

1. **Never cue an Agent SDK cell in unison.** This is the single highest-value mitigation, because the cost is concentrated entirely in simultaneous cold starts. Let learners start on their own.
2. **Run Agent SDK labs on the deployment with the most ITPM headroom that preflight reports.** At the 40,000 ITPM default, about one cold session per minute fits; in the reference environment Sonnet 5.5 (500,000 ITPM) absorbs a class of 12 in one wave and Opus 5.5 (157,000 ITPM) about five to eight cold starts a minute. Re-check on the day: the allocation is per deployment and shared across the subscription.
3. **Keep the segment continuous.** Don't break in the middle of an Agent SDK lab; the 5-minute cache expiry turns the resumption into a second wave of cold starts.
4. **Demonstrate rather than have everyone run it.** For a class above about six with no per-learner deployment, the first cold start is a demo. The warm exercises after it are fine hands-on.

Budget (re-priced from the earlier token counts; re-measure in T24): on Opus 5.5, one cold start per learner per segment at about $0.09 input-side, plus warm calls at about $0.004 input-side, plus output tokens at $20 per million. Twelve learners with one cold start and five warm calls each is about $1.30 before output; on Sonnet 5.5 the cold start is about $0.08. The tool-and-MCP lab was heavier at $0.05 per run on the earlier line-up - budget that lab separately.

Do not present this as a defect. It is the price of the agent harness, and it is the right trade when you need the harness. It is a bad trade for asking a question, and learners should leave understanding exactly that distinction.

The preflight command `fsi-workshop preflight --class-size <n>` computes the Messages API case and FAILS (not warns - FAILS) if the class will not fit within the token budget. This is a gate. Do not override it and proceed anyway. Scope boundary: preflight models the Messages API request profile, so it does **not** account for the Agent SDK harness overhead. Apply the guidance above when scheduling the Agent SDK notebooks (30-33).

### Three mitigations and their real costs

There is no free option. Choose one.

| Mitigation | How it works | Real cost |
|-----------|-------------|----------|
| Request a quota increase | Ask Microsoft to raise the applicable RPM, ITPM, or OTPM quota | Lead time of days to weeks. May be refused. Must be requested at T-14, not T-0. |
| Split the class into waves | Run the exercise with half the class, then the second half | Doubles the wall-clock time for every synchronised exercise. A 45-minute lab becomes 90 minutes. Total half-day format becomes a full day. |
| Reduce per-request tokens by shortening shared context | Cut the system prompt or the example scenario context | Weakens the prompt-caching lessons in notebooks 07 and 20, which rely on a long repeated context. They still run, but the cache savings are smaller and less visible. |

---

## Timing table - half-day format

**Scope: the golden path only - 5 of the 24 catalog modules, roughly notebooks 01-13 and 22-25 of 36.** The other 19 notebooks are shipped and self-paced; see [`docs/take-home.md`](../take-home.md).

Total planned time: **3 hours 55 minutes including both breaks.** Allow a 15-minute buffer for technical issues.

These segment durations are what a facilitator measured in the room, and they are **compressed** against the durations in `config/lab-catalog.yaml` (which allows 40 min for Messages API, 45 for prompting, 45 for structured outputs and 50 for tool use). Running to catalog durations pushes the day to about 4 h 20 min and it is no longer a half-day. If you have the time, use the catalog numbers; if you are selling a half day, use these and accept that discussion gets cut short.

| Segment | Duration | Notes |
|---------|----------|-------|
| Welcome, housekeeping, repo clone | 15 min | Includes unset-ANTHROPIC_API_KEY check |
| 00-setup: Environment setup and preflight | 30 min | Longest per-learner variation here; have a helper if class > 8 |
| notebooks 02-05: Basic Claude API calls on Foundry | 25 min | First live call; expect one 401 per class |
| Break | 10 min | |
| notebooks 06-09: Prompt engineering and context | 40 min | Most discussion happens here; allow overrun |
| notebooks 22-25: Tool use | 45 min | Prompt-injection demo is the moment of most engagement |
| Break | 10 min | |
| notebooks 10-13: Structured outputs | 45 min | JSON schema errors are common; leave 5 minutes for debug |
| Wrap and Q&A | 15 min | See demo-script.md for the five-minute wrap content |
| **Total** | **3 h 55 min** | Includes both 10-minute breaks; excludes the 15-minute buffer |

---

## Incident response guide

| Symptom | Likely cause | Fix | How long |
|---------|-------------|-----|---------|
| HTTP 401 on first call | Entra role assignment not propagated yet | Wait 5 minutes, then re-run `az account get-access-token` to force a fresh token | 5-10 min |
| HTTP 429 storm when class runs a cell together | Synchronised requests exceeding RPM, ITPM, or OTPM | Stagger execution: count off learners 1-4, 5-8, 9-12 with a 20-second gap between groups | 2 min to organise; recovers immediately |
| `ValueError: base_url and resource are mutually exclusive` | Learner has set **both** `ANTHROPIC_FOUNDRY_BASE_URL` and `ANTHROPIC_FOUNDRY_RESOURCE`. `.env.example` ships the first uncommented and the second commented out for exactly this reason - they are alternative locators, not a pair | Unset one of them; keep `ANTHROPIC_FOUNDRY_BASE_URL` | 5 min |
| Requests going to `api.anthropic.com` instead of Foundry | `ANTHROPIC_API_KEY` is set in the learner's environment from a previous project | Run `echo $env:ANTHROPIC_API_KEY` (Windows) or `echo $ANTHROPIC_API_KEY` (macOS/Linux); unset it | 2 min |
| Zero quota / no model available | Subscription is a Free Trial | No fix on the day. The learner cannot participate on their own subscription. Pair them with another learner. Flag for follow-up. | Immediate pairing |
| `az: command not found` in a freshly opened terminal | Corporate machine image has `az` in a specific shell profile only | Open the specific shell the image expects (often Git Bash or a specific PowerShell profile), or install Azure CLI | 5-15 min |
| Corporate proxy blocks `*.services.ai.azure.com` | Proxy policy does not include the Foundry endpoint | Raise with the customer's IT team before the event. No in-room fix. | Must be pre-resolved |

---

## Facilitation guidance for hard moments

### Why there is no API key

Most learners have used an API key before. The absence of one is confusing.

Explanation: the Foundry resource has `disableLocalAuth: true`. The platform itself rejects API keys - there is no key to configure even if you wanted one. Authentication goes through Microsoft Entra ID, which means your Azure credentials are the credentials. The `DefaultAzureCredential` in the code picks this up automatically. This is a deliberate design choice for enterprise environments: no secret to rotate, no secret to leak, access controlled by Azure RBAC.

### Why `temperature` is refused

Learners expect `temperature` to be a universal parameter.

Explanation: on the current Claude 5.5 models, sampling parameters have been removed in favour of `output_config.effort`. In `anthropic` 2.x, `messages.create()` no longer has `temperature`, `top_p` or `top_k`: passing one raises `TypeError` before any request is sent. A raw HTTPS call still gets HTTP 400 from the platform under both `anthropic-version` values, with different messages: "deprecated for this model" under `2023-06-01`, a schema error ("Extra inputs are not permitted") under `2026-10-21`. The replacement is `output_config.effort`. It is not a soft warning. Show the error live; it is more convincing than a slide. Notebook 04, the failure-modes notebook, covers this deliberately.

### Which model each role uses

The reference environment now deploys the Claude 5.5 line-up: `small` is `claude-haiku-5-5`,
`sonnet` is `claude-sonnet-5-5` and `opus` is `claude-opus-5-5`. The high-volume steps run on
Haiku 5.5 again; earlier releases of this workshop had no Haiku deployment and ran them on Sonnet.

List pricing (from `config/models.example.yaml`, checked 2026-12-14):

| Model | Input per Mtok | Output per Mtok |
| --- | --- | --- |
| Claude Haiku 5.5 (up to 100K prompt tokens) | $0.10 | $0.50 |
| Claude Sonnet 5.5 | $2 | $10 |
| Claude Opus 5.5 | $4 | $20 |

Microsoft documents that Foundry converts token usage at Anthropic's published per-model rates
before CCU invoicing ($0.01 per CCU, MACC-eligible); customer discounts, currency and tax remain
contract-specific. Haiku 5.5 has a higher long-context tier above 100K prompt tokens, and the
default quota for each 5.x model is 40 RPM / 40K ITPM / 8K OTPM, subscription-wide per model and
version.

---

## Accessibility during delivery

- Enable captions before learners join. Do not wait to be asked.
- Describe what is on screen before interacting with it. Say "I am clicking the Submit button in the top-right corner of the form", not "I am clicking this".
- Never say "the red one" or "the highlighted item". Use position and label.
- Do not use timed exercises as the only path through a section. If you use a timer for pacing, provide a pre-completed state that learners can restore.
- Allow keyboard-only learners extra time for any portal step. Note where keyboard navigation differs from mouse navigation.
- Post all URLs in the chat as text, not just shown on screen.

---

## Stop/go decision rule

Cancel or reduce scope on the day if any of the following is true:

| Condition | Decision |
|-----------|---------|
| Preflight fails for more than 20% of learners and the cause is not a resolvable token issue | Stop. Do not proceed. Pair learners or reschedule. |
| The Foundry endpoint is returning 5xx errors for all requests | Stop. This is a platform issue. Escalate to Microsoft support. |
| Corporate proxy is blocking the endpoint for all learners | Stop. This must be resolved at the network layer before the workshop can proceed. |
| Class size exceeds safe TPM capacity and no mitigation is in place | Reduce scope: wave execution for every synchronised exercise, or cut notebooks 22-25 and 10-13 and leave them for self-paced work after the event. |
| One or two learners have unresolvable issues | Continue. Pair the affected learners. Do not hold the class for individual setup problems beyond 10 minutes. |
