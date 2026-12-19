# Hosted and voice notebooks: validation evidence

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Source review: 2026-12-15. **Live run pending (T24)** for notebooks 49-52.
No successful execution date, model usage or Azure cost is claimed for these
four notebook sources. Earlier platform probes retain their own dates and scope;
they do not validate this hardened runtime, schedule, case workflow or voice call.

The current team plan permits source publication while T24 owns sequential live
validation. Release still requires every live outcome below. The catalog's
`built` state means the source and generated notebook exist; it is not a service
compatibility verdict. Teaching durations remain estimates.

| Notebook | Source and local evidence | Required T24 service evidence |
| --- | --- | --- |
| 49, hardened hosting | Maker/checker binding, amount ceiling, exact toolbox-result validation, isolated policy payload and readiness checks | Successful azd deployment; immutable toolbox `tools/call`; account-scope Foundry User for each new identity; policy PUT/GET readback; Audit reachable and Enforced denied for the same destination; allowed route still reachable; existing agent before/after regression; actual dangling-policy rejection or fail-open outcome |
| 50, routines | Minimized D07 snapshot, matching dispatch ID, temporary future timer and disabled-cron restoration, pending-only retained draft and synthetic self-approval denial | 08:00 UTC configuration; one completed manual dispatch; readback disabled in success/failure paths; separately retrieved Claude draft remains pending; dispatch cost reservation distinguished from measured usage |
| 51, durable case and memory | D03 allow-list, input/result digests, intent before effect, completed-stage reuse and refusal to replay uncertain effects | Verify GPT-5.5-or-later chat and text-embedding-3-large families; one memory extraction and search; Claude draft; fresh execution then a second interpreter execution on the same disk without repeating completed stages; uncertain operation IDs retained |
| 52, cascaded voice | D06 safe utterance projection, signed session-bound local step-up, replay rejection, bounded audio and strict token-usage validation | Actual input PCM and non-silent returned PCM; intelligible spoken reply checked against both transcripts; denial event from this live exchange; separate local positive step-up fixture; dated model, agent version, usage and audio receipts |

All four notebooks use the shared runner. Sampling-negative requests send the
removed typed field through `extra_body` and require a service HTTP 400 naming
`temperature`. Authentication, transport and unrelated validation errors fail.
Automatic model retries are disabled; rejected requests count toward the shared
four-request allowance with zero **reported** inference tokens.

Each notebook limits Claude token estimates to USD 0.50 per execution. Hosted
compute, interpreter sessions, GPT memory, embeddings and speech are separate
meters. A complete dollar ceiling is unavailable until T24 records their actual
usage and applicable prices. Memory TTL is retention, not a spending cap.

## Live sequence and private receipts

1. Run notebook 49's public provisioner in the run sheet's prepare, Audit,
   Enforced and dangling order. Read its existing journal before a retry. Keep
   exact resource IDs, operation receipts and before/after snapshots private.
2. Execute 49 and then 50. A manual routine dispatch is not evidence that the
   08:00 clock trigger fired, and the synthetic checker is not a human sign-in.
3. Execute 51 with a new case-run identifier, then run it in a second process
   with the same identifier. Label cached results with their original dates.
4. Execute 52, play its returned WAV, and compare speech with the transcript and
   actual gate event. A successful agent registration or a WAV header is insufficient.
5. Record execution dates, actual model families/deployments, token counts,
   service meters, costs or explicit unpriced components, and cleanup ownership.
   Sanitize public evidence; raw receipts stay in the ignored artifact directory.

No new cloud operation was performed during this source-recovery review.
Resource naming rules and retention owners are in the
[cleanup inventory](../delivery/cleanup.md#hosted-and-voice-lab-inventory-49-52).
Missing required evidence is a failed or pending live validation, never a pass.

## Source and contract review

The four specs contain objectives, business roles, diagrams with text equivalents,
compatibility links and pending dates, prerequisites and explicit cost limits,
Public synthetic-data statements, environment/authentication tables, numbered
exercises, explanations, failure injections, responsible-AI checkpoints,
knowledge checks with answers, optional challenges, sanitized expected output,
runner commands, cleanup guidance, primary references, accessibility notes,
minimum live paths, safe stops and model-specific negative tests.

The hosted, memory and voice source audits pin the adapted MIT samples. The
routine's schedule/dispatch samples and every other adaptation are attributed
by path and SHA in [NOTICE](../../NOTICE.md). Local tests prove deterministic
boundaries; only the T24 receipts can establish the service behaviors above.
