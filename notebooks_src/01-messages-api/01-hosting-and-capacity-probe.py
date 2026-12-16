#%% md
# 01 - Which Claude am I actually running, and what does it cost me?

**Duration** 20 minutes | **Tier** Core | **Path** Live platform state, no model call

## What you will do

Interrogate the live Foundry control plane and answer three questions that every
other lab depends on:

1. Which **hosting version** is this deployment actually on?
2. Which **capabilities** does that hosting choice cost me?
3. Does my **class** fit inside the deployment's rate limits?

## What you will learn

1. Why the hosting answer is derived from quota *consumption*, not from a name.
2. That "Claude on Foundry" is two different products with different capability
   surfaces, and the difference is invisible from the SDK.
3. How to size a room before it arrives, rather than discovering the ceiling at
   09:15 with fifteen people watching.

## Example scenario

You are the architect who has to sign the design record for a complaint-triage
service at a retail bank. The record has a line that says which Claude hosting
path the service runs on. Somebody will read that line during an audit.

This notebook produces the evidence required for that architecture record.

## The Claude 5.5 line-up on Foundry

| Model | Hosted on Azure | Hosted on Anthropic | Workshop role |
|---|---|---|---|
| `claude-opus-5-5` | GA | GA | `opus` |
| `claude-sonnet-5-5` | GA | GA | `sonnet` |
| `claude-haiku-5-5` | GA | GA | `small` (most labs) |

Anthropic's preview tiers (Claude Fable, and the gated research preview Claude Mythos) are
Anthropic-hosted only and not deployable Hosted on Azure, so no lab depends on them.
Claude usage on Foundry bills in Claude Consumption Units (CCU, USD 0.01 each)
and is MACC-eligible. Data Zone (US) deployments exist Hosted on Azure only and
carry a 10% price uplift. The default pay-as-you-go quota for the 5.x models is
40 RPM, 40,000 ITPM and 8,000 OTPM per model and version, shared across the
subscription in a region.

## No model call

Nothing here spends tokens. Every cell reads control-plane state through
`az`. That is deliberate: you should be able to answer "what am I on?" without
paying for it, and without needing a working inference path.

#%% md
## 1. Bootstrap

The probe logic lives in `src/fsi_workshop/architecture_probe.py`, so the
same code backs both the notebook and the CI path. Import it rather than
re-implementing it - a second copy of the hosting-detection rule is a second
thing to get wrong.

#%% code
import json
import sys
from pathlib import Path

# Make the shared workshop package and this lab's probe importable.
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT:
        raise RuntimeError("Could not locate the repo root from this notebook.")
    REPO_ROOT = REPO_ROOT.parent

if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from fsi_workshop.architecture_probe import (  # noqa: E402
    ProbeResult,
    compute_capacity,
    detect_hosting,
    load_capabilities,
)
from fsi_workshop.config import get_config  # noqa: E402

print(f"repo root: {REPO_ROOT}")

_settings, models = get_config()
print(f"resource: {models.foundry.resource}")
print(f"region:   {models.foundry.region}")
print(f"configured hosting (from config/models.yaml): {models.foundry.hosting_version}")

#%% md
## 2. The hosting question

`config/models.yaml` carries a `hosting` value. That value is a **claim**. This
section tests it.

Deployment names are aliases. The probe first reads the account's deployment
inventory and resolves each alias to its actual model name, model version and
SKU. It uses the explicit subscription and resource group from the workshop
environment; a configured model ID alone is not live evidence.

Anthropic models on Foundry expose two quota pools per model and SKU in a region:
one whose usage name ends in `.Azure` and one that does not. The probe requires
one consumed pool and checks that its hosting type agrees with the deployment's
actual model version. Both pools consumed, missing evidence or a disagreement
remain unknown. A single unresolved deployment prevents an overall match.

REJECTED: reading a `hostingVersion` property off the deployment, because no
such property is exposed. The deployment's actual model `version` is a corroborating
signal (for the 5.5 models, `1` is Hosted on Anthropic and `2` is Hosted on
Azure; `fsi-workshop preflight` checks it), but version numbering is per model,
so this probe checks both signals rather than deriving hosting from the alias.

This takes a few seconds - it is a real control-plane call.

#%% code
result = ProbeResult(
    resource=models.foundry.resource or "",
    region=models.foundry.region or "",
    configured_hosting=models.foundry.hosting_version or "",
)

# Same filter the CLI path uses: only Claude deployments, because the quota-pool
# rule below is an Anthropic-on-Foundry behaviour and says nothing about other
# model families sharing the account.
claude_deployments = sorted({
    spec.deployment for spec in models.models.values()
    if "claude" in (spec.model_id or spec.deployment or "").lower()
})
print(f"probing deployments: {claude_deployments}\n")

detect_hosting(result, result.resource, result.region, claude_deployments)

for evidence in result.deployments:
    print(f"{evidence.deployment}")
    print(f"  detected: {evidence.detected}")
    print(f"  evidence: {evidence.evidence}")

print(f"\nconfigured: {result.configured_hosting}")
print(f"detected:   {result.detected_hosting}")
print(f"match:      {result.hosting_match}")

for note in result.notes:
    print(f"note: {note}")

#%% md
### Read the `match` line, not the `detected` line

Three outcomes matter, and only one of them is boring:

- `match` - the config says what the platform says. Record it and move on.
- `mismatch` - your config is lying to every other lab in this repo. The
  capability table below will be wrong, and so will any customer document you
  generated from it. Fix `config/models.yaml` before continuing.
- `unknown` - the probe could not read quota usage, usually a permissions gap on
  the subscription rather than a Foundry problem. **Do not** resolve this by
  assuming the config is right. A hosting claim without platform evidence does
  not belong in an audit record.

#%% md
## 3. What this hosting choice costs you

`config/compatibility.yaml` is the repository's source of truth for what works
on which hosting path. This cell asks it a narrower question: given the hosting
version you were just shown, which capabilities are **not** available to you?

This is the list that belongs in a design record. "We chose Hosted on Azure" is
not a design decision. "We chose Hosted on Azure and therefore accepted the loss
of these N capabilities" is.

#%% code
load_capabilities(result)

lost = result.capabilities_lost
print(f"hosting: {result.detected_hosting}")
print(f"capabilities unavailable on this path: {len(lost)}\n")

for item in lost:
    print(f"- [{item['status']}] {item['capability']}")
    if item.get("qualifier"):
        print(f"    {item['qualifier']}")

if not lost:
    print("(none recorded for this hosting path - check that the probe resolved "
          "hosting at all, because an empty list and an unknown hosting look "
          "identical from here)")

#%% md
## 4. Does the room fit?

Microsoft Foundry enforces three independent Claude limits: **requests per
minute (RPM), uncached input tokens per minute (ITPM), and output tokens per
minute (OTPM)**. Which one binds first depends on the request profile.

If twelve learners each send a 2,000-token uncached-input request inside the
same minute, demand is 12 RPM and 24,000 ITPM. Against a smaller allocation
of 20 RPM and 20,000 input tokens per minute, ITPM binds first for this
exercise; the 5.x default of 40 RPM and 40,000 ITPM fits it. OTPM (8,000 by
default) binds first when twelve people each ask for a 1,000-token answer. Smaller high-frequency requests can bind on RPM, while long
generations can bind on OTPM.

Change `CLASS_SIZE` to the number of people who will actually be in your room.

#%% code
CLASS_SIZE = 12

compute_capacity(result, CLASS_SIZE)

for row in result.capacity:
    print(json.dumps(row, indent=2))

#%% md
### The mitigations, in the order you should reach for them

1. **Stagger the room.** Split into two halves that run cells a minute apart.
   Free, and it halves the peak.
2. **Move the heavy labs to the larger deployment.** Opus carries more input-token
   headroom than Sonnet on the reference account.
3. **Raise the quota.** Slow - this is a support request, not a slider - so it
   is a T-14 action, never a day-of one.
4. **Cut the lab.** Genuinely the right answer for the Agent SDK labs on a small
   deployment. A single cold Agent SDK session consumed 32,329 input tokens in
   an earlier reference run, which does not fit inside a 20,000 ITPM budget
   and takes most of a 40,000 one.

`fsi-workshop preflight --class-size <n>` runs this same arithmetic from the
command line, and it is what the facilitator checklist tells you to run at T-2
days. Scope boundary: preflight checks the deployment's observed RPM and
input-token allocation for the Messages API profile. It does not project OTPM
separately or account for Agent SDK harness overhead.

#%% md
## 5. Write the decision record

An architecture probe whose output lives only in a notebook cell has not
recorded anything. Persist it, so the design record cites a file with a date on
it rather than somebody's memory of a demo.

#%% code
artifact_dir = REPO_ROOT / ".artifacts"
artifact_dir.mkdir(exist_ok=True)
artifact_path = artifact_dir / "architecture.json"
artifact_path.write_text(json.dumps(result.to_dict(), indent=2), encoding="utf-8")

print(f"wrote {artifact_path.relative_to(REPO_ROOT)}")
print("\nsummary for the design record:")
print(f"  resource region:   {result.region}")
print(f"  hosting (claimed): {result.configured_hosting}")
print(f"  hosting (proven):  {result.detected_hosting}  [{result.hosting_match}]")
print(f"  capabilities lost: {len(result.capabilities_lost)}")
print(f"  class size modelled: {CLASS_SIZE}")

#%% md
## 6. What this notebook did not prove

Be precise about the edge of the evidence, because this output is going into a
document somebody will rely on.

- **It made no model call.** A green hosting result says the deployment exists
  and draws from a known quota pool. It does not say inference works, that your
  identity holds an inference role, or that the endpoint is reachable from the
  venue network. `fsi-workshop preflight` is what tests those.
- **The capability list is documentation-derived, not probed.** Rows in
  `config/compatibility.yaml` carrying `live_evidence` were reproduced against
  the reference account; the rest were read from vendor documentation. A row
  that says `missing` for Hosted on Anthropic has, in most cases, never been run
  here at all - nothing in this repository has been executed against an
  Anthropic-hosted deployment.
- **The capacity model is arithmetic, not a load test.** It multiplies an
  assumed per-request token cost by a class size. No sustained 429 has been
  deliberately triggered on this account, so the model has not been validated
  against real throttling behaviour.

#%% md
## Next

Notebook 02 makes the first real call and reads every field that comes back.

For the narrative version of everything above - including the 1M context window
rules, the US Data Zone Standard price multiplier, and why ZDR is not a Foundry
switch - read this lab's `README.md`.
