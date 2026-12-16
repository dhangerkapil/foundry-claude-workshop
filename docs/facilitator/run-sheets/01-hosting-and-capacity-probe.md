---
lab: 1
notebook: 01-messages-api/01-hosting-and-capacity-probe.ipynb
mode: demo-then-hands-on
duration_min: 20
needs: [Claude 5.5 deployments listed in config/models.yaml, Azure CLI sign-in (az login) with read access to the subscription's quota usage, config/compatibility.yaml]
capacity: {rpm_per_learner: 0, itpm_per_learner: 0, cold_start: false}
tasks: [CLD-001, CLD-002, CLD-010, FND-001, FND-002, FND-007, FND-010]
zt: [AI_000, AI_003, AI_077, AI_105, AI_128]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 01: which Claude am I actually running, and what does it cost me?

**Current source: live run pending (T24).** There is no live receipt of this control-plane probe against the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never completed (host overload: kernel start-up and Azure CLI token calls timed out); offline build `--check` and `--lint` pass. Duration 20 minutes. The notebook makes no model call and spends no tokens: every cell reads control-plane state through `az`.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 01-hosting-and-capacity-probe --timeout 300` once. Pass condition: Section 1 prints the repo root, resource, region and configured hosting; Section 2 prints `probing deployments:` with only Claude deployments, a `detected:` and `evidence:` line per deployment, and `match:` reading `MATCH` (uppercase, as the helper prints it); Section 3 prints `capabilities unavailable on this path:` with a count and one `- [status] capability` line each; Section 4 prints one JSON capacity row per modelled role, `sonnet` and `opus` only, for `CLASS_SIZE = 12`; Section 5 prints `wrote .artifacts/architecture.json` and the design-record summary.

The `match:` line has exactly four states. `MATCH`: record it and move on. `MISMATCH`: the detected hosting differs from the config, or deployments are split (`detected: mixed`); correct `config/models.yaml` before anyone runs a later lab. `unknown`: quota usage could not be read at all (a `Could not read quota usage ...` note and `quota unreadable` evidence per deployment); fix the identity's read permission or the `az` sign-in before the session. `unverified`: quota was readable but inconclusive for every deployment (evidence `ambiguous: azure_pool=... anthropic_pool=...`). The probe reads each pool's allocated capacity (`currentValue` of the per-model quota entry), not traffic, so ambiguity means neither pool shows an allocation for that deployment name (no matching usage entry, or zero capacity) or both pools do (for example another deployment of the same model in the other pool). This is not a permission problem, and sending inference requests does not change it: open the deployment and the region's quota page in the Foundry portal, check which pool (name ending `.Azure` or not) carries that deployment's allocation and what the deployment's own details show about hosting, and record the result by hand. If it is still ambiguous, keep `unverified` in the design record rather than claiming a hosting type.

The capacity rows cover only the `sonnet` and `opus` roles and project RPM and input-token (ITPM) utilisation; output tokens are not projected (the notebook says so). Size the `small` (Haiku) role and OTPM separately: compare each lab's `max_tokens` times concurrent learners with the OTPM values in `config/models.yaml`. Set `CLASS_SIZE` to the real headcount before the session, and also run `fsi-workshop preflight --class-size <n>`, which applies the same arithmetic and does make one model call.

## Talk track (under two minutes)

Say: "Before we call Claude, we prove which Claude we are on. The hosting line in a design record is derived from which quota pool the deployment consumes, not from a name or a config value. Then we list what that hosting choice costs us, and check that this room fits inside the Sonnet and Opus deployments' request and input-token limits. Output tokens and the Haiku role are sized separately."

Avoid saying: "the SDK tells you the hosting version" (no deployment property exposes it) or "a green probe means inference works" (this notebook makes no model call).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Section 1. Bootstrap | `import json` | Finds the repo root, imports the shared probe from `src/fsi_workshop/architecture_probe.py`, reads `config/models.yaml` | `configured hosting` line | The config value is a claim; the next cell tests it | `repo root:`, `resource:`, `region:`, `configured hosting (from config/models.yaml):` | Repo root not found: open the notebook from inside the repository; config error: rerun 00-setup |
| 1 | Section 2. The hosting question | `result = ProbeResult(` | Real `az` control-plane read of per-model quota entries; the pool whose `currentValue` (allocated deployment capacity, not traffic) is non-zero, with usage name ending `.Azure` or not, is the hosting evidence | `match:` line, not `detected:` | Quota allocation is the primary evidence; deployment model version is only corroborating | `probing deployments: [...]`, per deployment `detected:` and `evidence:`, then `configured:`, `detected:`, `match:` and any `note:` lines | `unknown` (quota unreadable): permissions gap or expired sign-in, do not assume the config is right; `unverified` (ambiguous pools): no permission problem and inference will not resolve it; check which quota pool holds each deployment's allocation in the portal, otherwise record `unverified`; `MISMATCH`: fix `config/models.yaml`; Entra token expired: `az login` again |
| 2 | Section 3. What this hosting choice costs you | `load_capabilities(result)` | Local read of `config/compatibility.yaml` for capabilities not available on the detected hosting path | The count and each `[status]` | This list, not "we chose Hosted on Azure", is the design decision | `hosting:`, `capabilities unavailable on this path: N`, one `- [status] capability` line each, with qualifiers | Empty list with an unknown hosting: the cell prints a warning that both look identical; resolve Section 2 first |
| 3 | Section 4. Does the room fit? | `CLASS_SIZE = 12` | Local arithmetic for the `sonnet` and `opus` roles only: class size times an assumed per-request token profile against each deployment's RPM and input-token allocation; OTPM is not projected | Which limit binds first | Stagger, move heavy labs, raise quota at T-14, or cut the lab, in that order | One JSON capacity row per modelled role (`sonnet`, `opus`), printed with `json.dumps(..., indent=2)` | Edit `CLASS_SIZE` to the real room; if a row does not fit, apply the mitigation list in the notebook |
| 4 | Section 5. Write the decision record | `artifact_dir = REPO_ROOT / ".artifacts"` | Writes the probe result to a local JSON file | The dated file the design record cites | A probe that lives only in a cell has recorded nothing | `wrote .artifacts/architecture.json`, then the summary: region, hosting claimed, hosting proven with match state (`MATCH`, `MISMATCH`, `unknown` or `unverified`), capabilities lost, class size modelled | Check `.artifacts/` is writable |

## Room risks and fallback ladder

- Learners without read access to subscription quota usage get `unknown` (quota unreadable). That is the expected teaching outcome for them, not a crash: say so and point at the facilitator's screen.
- Expired Azure CLI sessions stop Section 2: `az login` again on the project's tenant.
- Slow `az` calls on an overloaded host or venue network can exceed cell time-outs (the T11 attempts failed this way).
- The capacity rows are arithmetic, not a load test; no deliberate sustained 429 has been triggered on the reference account.

Ladder: re-run Section 2 after diagnosing (sign-in or permission) -> recorded output (recorded output pending T24; use the facilitator's own T-15 run) -> demo-only from the facilitator's screen -> skip the live probe and tell the room that hosting and capability rows were not proven today, only configured.

## Questions for the room and evidence

- If your design record says "Hosted on Azure", what evidence would an auditor accept for that line?
- Which capability on the unavailable list would change your hosting decision?
- For your own team size, which limit binds first: RPM, ITPM or OTPM? (The probe answers RPM against ITPM for Sonnet and Opus; OTPM and Haiku you work out from `config/models.yaml`.)

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [models and hosting](../../01-models-and-hosting.md). The capability list is documentation-derived except rows carrying `live_evidence` in `config/compatibility.yaml`; nothing in this repository has been run against an Anthropic-hosted deployment.

## Cleanup

The notebook writes `.artifacts/architecture.json` (local, ignored evidence; it carries the resource name and region, so review it before sharing). The T-15 runner also writes an executed copy under `.artifacts/executed/`. No Azure resources are created. See the [inventory](../../delivery/cleanup.md).
