---
lab: 44
notebook: 12-knowledge-and-iq/44-web-iq-adverse-media.ipynb
mode: demo-only
needs:
  - D05 local synthetic policy fixture for the current provenance exercise
  - Entra sign-in and a Claude model role for the reviewer
  - Separate paid entitlement and Scope evidence before any future live Web IQ call
capacity:
  requests_per_run_max: 2
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: 2026-12-17
by: codex
---

# 44 - Scoped adverse-media and regulatory-change evidence

**Accepted on 2026-12-17.** Claude reviewed a local fixture. Web IQ retrieval remains unverified. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

**Implementation mode:** **local provenance exercise** with an Entra-authenticated
Claude checklist over a labelled D05 fixture. **Web IQ retrieval: not demonstrated.** Do not describe a created
resource as unpaid or unavailable without evidence; resource creation and
application binding are distinct. A reconstructed response is not a recording.

**Dated setup evidence, 2026-12-15:** the dedicated Web IQ resource and
application/service principal exist. An app-only GET returned **HTTP 200 with
`[]`**. The portal reported **"No billing accounts are available for your account"**;
onboarding required a ServiceTree GUID absent from the project's
mapped environment. These are real setup outcomes, not evidence of retrieval.
The [shared Search/Content Understanding setup command](../../../12-knowledge-and-iq/README.md#provision-the-shared-services-once)
does not configure Web IQ and is not a prerequisite for this local exercise.

## Before (T-45 minutes)

Run `fsi-workshop preflight` and inspect the D05 local fixture. Its `.example`
URL is invented and is not fetched. The current notebook makes zero Web IQ
calls. Do not send real customer names or private records to a web search
service. Any separately provisioned paid resource still needs its actual price
basis and continued ownership recorded by the facilitator.

Validate the declared local mode with
`python scripts/run_notebooks.py --match 44-web-iq-adverse-media --timeout 600`.
Required evidence: **1 of 1** local-mode executions, with actual Claude model
and usage, fixture provenance, the negative checks and the explicit statement
that Web IQ retrieval was not demonstrated. A future live service call needs
the Scope, query, retrieval timestamp and returned sources; a recorded service
run needs the original response and date. A dated setup rejection may be shown
as failed setup evidence only. No successful live Web IQ run is claimed here.

The Claude token-budget guard is $0.25 and at most two requests. It does not cap
the Web IQ subscription or per-query charges. Prepare a text transcript of any
recording and the safe stop explanation before the room begins.

## Talk track (under 2 minutes)

"A Scope limits where we look. It does not establish that a claim is true,
current or about the right person. We preserve sources and uncertainty, then
ask a reviewer to decide what further checks are needed. An adverse-media
mention is not a finding of wrongdoing."

Name the mode out loud: live service call, recorded service run or local
provenance exercise. Work IQ and Fabric IQ are separate facilitator topics with
their own entitlements; this run is not evidence that those routes work.

## Run sheet

| # | Where to click | Exact cell / command | Behind the scenes | Point at | Say | Expected output (date, model) | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Facilitator's notebook, workshop kernel | First code cell under `1. Setup` | Fixes the current mode to local provenance exercise | Mode and Web IQ retrieval not demonstrated label | "This is a local fixture exercise, not a web search." | Explicit mode; no secret or endpoint shown. Live Claude record the date and model. | Stop if mode and missing service evidence are not explicit. |
| 2 | Notebook preparation cell | Code cell under `2. Data and preparation` | Loads the local D05 policy fixture and declared exact host | Invented .example URL and synthetic date | "This source URL was not fetched." | Labelled local source and approved host | Reject real customer inputs and ambiguous fixture provenance. |
| 3 | Notebook analysis cell | Code cell under `3. Retrieve or analyze` | Validates local provenance; makes no Web IQ request | Source host and zero service calls | "An allowlist bounds sources, not truth." | Retained fixture with Web IQ retrieval not demonstrated | Never manufacture a service response to keep the demonstration moving. |
| 4 | Notebook review cell | Code cell under `4. Claude review` | Calls Claude over the labelled fixture, with no-current-search instruction | Human-review checklist and declared mode | "A working Claude review proves nothing about Web IQ retrieval." | Bounded draft and actual model usage; fixture origin preserved | Stop after local provenance inspection if the model is unavailable. |
| 5 | Notebook negative cell | Code cell under `5. Negative exercise` | Tests an out-of-Scope/look-alike host and the model-specific unsupported path | Rejected evidence and actual model error | "A domain containing the approved name is not necessarily approved." | Host validation rejects the example; unsupported model request is recorded honestly | Do not pass rejected evidence onward to Claude. |
| 6 | Notebook evidence cell | Code cell under `6. Evidence` | Records local mode, actual Claude use, zero Web IQ calls and limitations | Web IQ retrieval not demonstrated | "This receipt cannot turn a local fixture into a service run." | Sanitized local-exercise receipt; separate setup evidence and standing charges | Keep service claims unverified if their actual evidence is missing. |

## Room risks and fallback ladder

For a separately prepared live service call, retry only when the service error
is transient and the declared call budget permits it. Otherwise show a genuine
recorded service run with its original date and text transcript. Without that
evidence, use the current **local provenance exercise**: local exact-host checks
and a permitted live Claude checklist over the labelled D05 fixture, always
stating **Web IQ retrieval: not demonstrated**. A genuine service/setup rejection
can be shown separately with its date and exact sanitized error. It is not a
retrieval success. Do not switch to unrestricted search. The safe stop point is
the inspected local provenance table before Claude.

## Questions for the room

1. What does an approved source domain prove, and what does it leave unresolved?
2. What evidence distinguishes a genuine replay from a reconstructed fixture?
3. Why can a search result not establish that a fictional subject and a similarly
   named real person are the same entity?

## Evidence and known issues

**Earlier evidence.** A historical direct code-cell exercise on 2026-12-15
used 890 input / 1,237 output Claude tokens with a configured-rate estimate of
USD 0.000708. That result is not a clean current notebook-runner receipt.
Web IQ service/setup evidence stays separate from this local exercise; no
successful retrieval is claimed. No task/Zero Trust mapping is assigned. Review the
[dated validation ledger](../../probes/knowledge-iq.md),
[compatibility matrix](../../compatibility.md),
[known issues](../../../config/known-issues.yaml) and
[responsible-AI guidance](../../governance/responsible-ai.md). Provide every
source URL and recording explanation as selectable text. Inventory any new
resource in [cleanup](../../delivery/cleanup.md); no deletion runs from this lab.

Known issue `web-iq-profile-onboarding-unavailable` records the tested billing
profile and onboarding limitation. Revalidate the live route only after an
authorized application profile is available; resource presence alone is not
sufficient evidence.

## Primary references

- [Web IQ overview](https://learn.microsoft.com/web-iq/overview)
- [Claude citations](https://platform.claude.com/docs/en/build-with-claude/citations)
- [Primary-source register](../../references.md)
