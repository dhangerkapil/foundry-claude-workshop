# T16 knowledge and IQ implementation plan

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Scope: catalog modules 29-32, notebooks 41-44 in `12-knowledge-and-iq/`.
Owner: Codex. Reviewer: Claude. Parent upgrade plan and its team rules govern.

## Acceptance and evidence

| Requirement | Deliverable | Evidence needed |
| --- | --- | --- |
| D05 extractive KB retrieval to Claude citations | Notebook 41, shared adapters | J434 on 2026-12-15: clean seven-cell notebook run, three native citations, Haiku 5.5 1,718/899 tokens, USD 0.0006213 estimate, actual negative HTTP 400; preserve its source snapshot |
| Need-to-know retrieval | Notebook 42, ACL negative tests | Test-user create returned HTTP 403; synthetic push-ACL fallback is explicit. Current clean notebook live run pending (T24); native user authentication remains outside that fallback |
| D04 extraction and human review | Notebook 43, confidence gate | Historical extraction only; current GPT 5.5-or-later analyzer support and clean confidence-gated notebook live run pending (T24). Preserve original-application consistency labels and missing/low-confidence holds |
| Paid Web IQ Scopes extension | Notebook 44 | Genuine dated setup evidence plus the permitted labelled local provenance exercise. Current notebook live run pending (T24); Web IQ retrieval not demonstrated |
| Reproducible and teachable labs | Specs, rendered notebooks, four run sheets, README, concept doc | Twenty-point contract; all applicable offline repository gates, source/build identity and rendered inspection |
| Accurate publication | Catalog, compatibility, cleanup, NOTICE | Built artifacts with explicit pending-live labels; source path/SHA/license; no environment identifiers. T24 live validation gates workshop release |

## Execution

1. Inspect current SDKs, mapped environment, D04/D05, and cited sample contracts.
2. Provision new `fsiws-` Search and Content Understanding resources with Entra-only
   access, minimum suitable tiers, tags, and cleanup inventory. Never modify existing
   resources. Record exact operations locally under `.artifacts/t16/` and on AgentBus.
   Grant the signed-in principal Search Service Contributor and Search Index Data
   Contributor on the new Search service, and Cognitive Services User on the new
   Content Understanding account. Use deterministic role-assignment IDs and inventory
   every assignment. Read the prebuilt-document analyzer's supported models, deploy
   a supported GPT 5.5-or-later completion model and text-embedding-3-large on this new account
   with `fsiws-` names and the smallest available capacity, and pass their mappings
   per analysis request. Record GPT token/page charges separately from Claude tokens
   and the recurring Search charge; do not claim an all-service token-budget cap.
   Attempt creation of two disabled Entra test identities with generated passwords
   that are never logged; record the Graph result privately. If directory policy or
   permissions refuse creation, use synthetic push-ACL principals and label the
   result as trusted-application filtering, not delegated two-user authentication.
3. Implement pure security/citation/confidence helpers and tests (delegated T32),
   live adapters and notebook specs (T16), and teaching/run-sheet docs (T33).
4. Preserve existing dated live receipts, including J434 for notebook 41.
   Per the lead's 2026-12-15 team-rule update, hand remaining live runs to T24's
   sequential pass using the configured reference Foundry project and a
   Sonnet/Haiku 5.5-or-later deployment. Mark README, run sheets and compatibility
   rows "live run pending (T24)" until actual receipts exist. T24 must recheck
   notebook 41's source identity and rerun if later behavioral changes invalidate
   its preserved evidence. Keep raw receipts ignored; publish sanitized evidence.
5. Integrate shared metadata with short leases, generate artifacts, run all gates,
   review and commit scoped paths only. Request final review and address findings.

## Boundaries

Knowledge-base planners and synthesis use GPT; Claude consumes extractive evidence.
No planner model is needed for the minimal retrieval route. ACL filtering precedes
model access and denies empty/invalid principals. Confidence gates fail closed.
All data is synthetic Meridian data. No customer decisions, API keys, deletion code,
unlicensed copied samples, pushes, or changes to another project's resources.

Current status: built artifacts are prepared for offline publication. Notebook 41
has verified 2026-12-15 evidence; clean notebook runs 42-44 and current CU model
readiness remain explicitly pending in T24. Current offline gate receipts and
the scoped commit accompany the publication review; this plan alone does not
establish final gate or task approval.

Prerequisite correction (Q78/Q82 handoff): the CLI reports a warning when the
notebook kernel is present without a standalone notebook server, explaining the
supported VS Code Jupyter extension route. A missing kernel still fails. Cover
server-present, kernel-only and missing-tooling branches with offline tests.
