# Facilitator guide

**Ask before showing the rule.** “Meridian has a $10,000 wire, a human ready to release it and no checker approval. Allow or deny?” Take a prediction and a reason from each learner. Then open the [ten-minute challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/) and follow the [demo script](demo-script.md#first-ten-minutes). No Azure account is needed for the opening.

## Pick a route

The [workshop guide](https://dhangerkapil.github.io/foundry-claude-workshop/guide/) groups nine pillars into five sessions. Run one or build a series. [Run sheets](run-sheets/) 01–36 cover the earlier sequence through Foundry Agent Service. Sheets 37–62 continue through the examiner capstone. Check the [dated evidence](../../WORKSHOP-VALIDATION-REPORT.md) and prerequisites for each live segment.

| Session | Labs in order | Decision for the board | Evidence and recipient |
| --- | --- | --- | --- |
| A · Foundations and Claude | 02, 16, 18 | Pick a first use case and reviewer. | Show the sponsor the response, citation and effort comparison. |
| B · Tools and knowledge | 22, 24, 38, 41 | Assign an approver to every write. | Give Payments operations the tool list, approval log and policy source. |
| C · Agents and workflows | 30, 36, 46 | Choose a runtime, identity and human checkpoint. | Walk the platform owner and BSA officer through the draft and review decision. |
| D · Evaluation and governance | 53, 57 | Locate enforcement of the payment rule. | Show model risk the trace, denied call and any missing engine evidence. |
| E · Operations and capstone | 60, 62 | Decide which gap to close first. | Give the sponsor cost per case, pack digests and a restorable plan. |

Use the [practice prompts](demo-script.md#choose-the-session) for unavailable labs. Separate learner runs, facilitator demos, dated examples and offline practice. Record skipped steps. Ask each learner to show what changed a decision, cite a source and give a human a dated action.

## Timing for one half-day

Allow **3 hours 55 minutes** for one selected route with two breaks. Adjust within the [delivery guide](https://dhangerkapil.github.io/foundry-claude-workshop/guide/delivery-guide/) range of 3–6 hours to accommodate run sheets and staggered starts. Schedule setup ahead and a separate hour for sponsor closeout after the final session.

| Elapsed | Minutes | Activity |
| --- | ---: | --- |
| 00:00–00:15 | 15 | Assign roles, predict, change one input and import the synthetic handoff. |
| 00:15–01:15 | 60 | First lab block. Each pair finds a source and records one decision. |
| 01:15–01:25 | 10 | Break. |
| 01:25–02:40 | 75 | Second lab block. Swap roles and check the explanation against evidence. |
| 02:40–02:50 | 10 | Break. |
| 02:50–03:45 | 55 | Review pillar tasks, risks and dates. Have a partner verify the report. |
| 03:45–03:55 | 10 | Teach-back, JSON backup, feedback and next owner. |

## Pre-event checklist

- **T−14 days** — Confirm sponsor, model-risk lead and scope. For live work check [subscription eligibility, Marketplace terms and inference access](../../00-setup/README.md), hosting, residency, required Claude 5.5 deployments, quota and [cost allowance](../delivery/cost-model.md). Schedule the optional [readiness assessment](../delivery/readiness-assessment.md) privately in an authorized non-production scope.
- **T−7** — Send learners only the [setup guide](../../00-setup/README.md) and [prediction worksheet](../take-home.md). Keep the run sheets with facilitators and hold the answers until everyone has made a first prediction. Install the locked environment in advance, especially the large Agent SDK bundle. Confirm the kernel and arrange captions.
- **T−2** — Check each live participant on the delivery network. Verify project, search, tool and identity dependencies. Lab [36](run-sheets/36-hosted-claude-agent.md) calls two hosted agents prepared by the facilitator. Lab [53](run-sheets/53-claude-tracing-insights.md) needs connected Application Insights and a verified GPT-5.5 or later judge.
- **T−1** — Check [compatibility](../compatibility.md) and [known issues](../../config/known-issues.yaml). Rehearse the [restore](../take-home.md#prove-someone-else-can-resume) with synthetic data. Print the case table and cover the answer column.
- **T−0** — Enable captions. Share text links and a readable exercise window only. Use an isolated browser profile. Keep terminals, portals, assessments and logs off screen.
- **T+1** — Reconcile usage and [inventory resources](../delivery/cleanup.md). Confirm retention and authorized cleanup with the owner. Leave shared resources alone. Review [feedback](feedback-form.md) and assign a fix, date and verification step.

## Private setup checks

For no-network practice, `fsi-workshop assess --dry-run --json-out readiness-practice.json` writes a sample with skipped checks. Choose an unused filename. It validates no environment. A real assessment reads Azure configuration and can make a billable model call with `--smoke`.

For live work use Entra ID. Run privately from the repository root in the activated workshop environment. Check the workshop `.env` and process environment by **name only**.

```sh
python -c "import os; from fsi_workshop.config import load_env; load_env(); print([k for k in ('ANTHROPIC_API_KEY','ANTHROPIC_AUTH_TOKEN','ANTHROPIC_FOUNDRY_API_KEY','ANTHROPIC_FOUNDRY_AUTH_TOKEN') if os.getenv(k)])"
```

An empty list means none of these variables has a value in that process. If names appear, pause live work. Follow [authentication guidance](../authentication.md) in a clean workshop shell and restart the kernel. Never display a key, token or full environment. The [shared check](../../src/fsi_workshop/config.py) rejects the two Foundry credential variables.

Confirm the intended tenant and subscription privately. Use exactly one of `ANTHROPIC_FOUNDRY_BASE_URL` or `ANTHROPIC_FOUNDRY_RESOURCE`. Verify the roles in `config/models.yaml`. Run `fsi-workshop validate-config` for local validation. For authorized live work run `fsi-workshop preflight --class-size 12` with the actual number sharing the resource. Full preflight includes a billable smoke call. [Preflight's offline option](../../src/fsi_workshop/cli.py) (`--offline`) skips inference but still queries Azure.

## Capacity planning

Preflight projects requests per minute (RPM) and uncached input tokens per minute (ITPM) for the configured profile. Check output tokens per minute (OTPM) separately. Allow for other workloads and every tool turn.

Ten learners each sending one request with 2,500 uncached input and 500 output tokens in a minute need 10 RPM, 25,000 ITPM and 5,000 OTPM. At the [example limits](../../config/models.example.yaml) of 40, 40,000 and 8,000 that consumes 25%, 62.5% and 62.5% respectively. Actual allocations vary.

Budget each Agent SDK cold start separately. [Lab 30](run-sheets/30-agent-sdk-on-foundry.md) plans for 35,000 ITPM per learner. At 40,000 free ITPM start one at a time and wait for headroom, or demonstrate once. Count cache writes as uncached input. Cache hits still consume request and output capacity. Plan for a cold start after a break.

## Stop/go decision rule

Aim for the delivery guide's 90% preflight target. Each live participant needs their own passing checks, the lab prerequisites and enough budget and quota. Review warnings and resolve required manual checks. A skipped check gives no assurance. Move affected learners to paired observation or practice and schedule the missing evidence with its owner.

## Incident response guide

| Symptom | Action now | Keep learning |
| --- | --- | --- |
| Identity mismatch, 401 or 403 | Stop the call. Have the owner check identity, tenant, role and scope privately. | Compare the actor and checker on the case card. Never share credentials. |
| 429, capacity failure or budget stop | Stop sends. Preserve usage and unresolved reservations. Replan smaller waves. | Use the [cost example](../delivery/cost-model.md#cost-per-case-without-azure). |
| Missing deployment, service, proxy or CLI error | Record the failed step. Keep policy and network settings intact. | Use the challenge, a dated example or the paper exercise. |
| No trace, no ACS engine or incomplete capstone | Mark the precise gap. Keep original files private. | Teach the reference decision. Merge only available synthetic evidence. |
| Empty board or storage warning | Check the browser profile, origin and `?workshop=challenge-a1`. Export JSON before navigating if saving is blocked. | Restore into an empty profile with storage enabled. On paper retain role, date, decision and evidence gap. |

## Accessibility during delivery

Read inputs and reasons aloud. Name controls by label, allow keyboard navigation and offer written or spoken predictions without a timer. Provide text copies of the case and recovery steps. Use only synthetic records and role names on the public board. Browser storage is shared across the origin. Keep customer information and real environment details off that board.
