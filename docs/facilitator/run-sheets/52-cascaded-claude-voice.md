---
lab: 52
notebook: 14-hosted-and-voice-agents/52-cascaded-claude-voice.ipynb
mode: extension-demo
needs:
  - Entra sign-in and a self-deployed Claude role with Foundry voice access
  - Projects SDK voice dependencies and synthetic D06 PCM input
capacity:
  requests_per_run_max: 4
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: true
tasks: []
zt: []
last_verified: null
by: codex
---

# 52 - Cascaded Claude voice: facilitator run sheet

**Accepted on service-log evidence after the 2026-12-18 re-run.** Both realtime responses carry their response IDs, but the realtime client receives only speech meters. J935 ran the earlier strict usage check, which raised after saving its receipt. The shipped notebook reports instead (tested offline only): it prints each response ID, says Claude usage was not exposed, and keeps the USD 0.000696 reservation per response. It still raises on a missing response ID or malformed usage. The measured Claude usage is in the Foundry account's diagnostic logs (AzureDiagnostics `VoiceLive_ResponseDone` rows carry each response ID and its Anthropic usage), not in the realtime events. A read-only log check matched each response ID to one Anthropic call and its usage (725/84 and 788/67 Haiku 5.5 tokens, USD 0.0002268), replacing the USD 0.001392 reservation. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

Do not advertise this as a
successfully delivered voice lab until the receipt contains playable audio and a live
unauthenticated denial. Positive step-up is a labelled local fixture. Source publication does not establish service availability.

## Before

Use the locked workshop environment with the Projects SDK voice dependencies. Confirm
a self-deployed Claude role, voice service availability in the selected project and
the Entra sign-in. Do not print endpoint identifiers or credentials. D06
`CALL-2026-1109` is a lost-card case; use only its first utterance, never its historical
DOB/SSN/OTP lines. Windows synthesizes it with an installed system voice. Elsewhere
provide a synthetic PCM16, mono, 24000-Hz WAV via `FSIWS_VOICE_INPUT_WAV`.

Acceptance command after provisioning:
`python scripts/run_notebooks.py --match 52-cascaded-claude-voice --timeout 300`.
Pass condition: 1/1 notebook completed, output WAV nonempty/playable, both caller
and assistant transcripts captured, unverified ticket denied live and local verified fixture
queued, model-specific HTTP 400 and assertion replay rejected. Listen to the output
and compare it to the transcript; a valid WAV header does not prove intelligibility.

## Talk track

Claude supplies the conversation reasoning inside a speech pipeline. Authorization
still belongs in code. The caller can request a service but cannot assert their own
identity. Our separate bank-app provider is an explicit test fixture: the lab proves
the application boundary, and queues only a synthetic review ticket. Avoid saying
that Entra authenticated the caller or that a real card was blocked.

## Run sheet

| Step / exact cell | Where to click or run | Behind the scenes | Point at / say | Expected output |
| --- | --- | --- | --- | --- |
| 1 / `call = read_lost_card_call(...)` | Notebook step 1 | Project D06 before synthesis; read PCM header | Only one safe utterance leaves the fixture | Lost-card text; input duration <=15 s |
| 2 / `gate.dispatch("spoof", ...)` | Step 2 | Treat an empty argument string as `{}` and reject model-provided authorization flags | Speech and tool arguments are untrusted | `PermissionError` for a fabricated field. Both no-argument encodings return the same denial and leave the ticket empty |
| 3 / `create_voice_agent(project, model)` | Step 3; Foundry project's Agents list | Create or reuse immutable self-deployed Claude definition | Registration is not execution evidence | Model type; 192-token cap; persistence false |
| 4 / `unverified = exchange_audio(...)` | Step 4 | Actual input PCM, tool request, host denial, generated PCM | Model cannot override host refusal | `step_up_required`; WAV and transcript |
| 5 / `gate.accept_step_up(...)` | Step 5 | Local synthetic app callback validates session, subject, nonce and freshness | This receipt never enters model context; no second voice session | Only a synthetic human-review ticket is queued locally |
| 6 / negative request | Step 6 | Claude rejects unsupported sampling; host rejects replay | Voice does not restore unsupported Claude parameters | HTTP 400 and receipt rejection |
| Audio and evidence | Play the output below step 4 | Local WAV/JSON retention | Compare speech with transcript and actual gate event | Intelligible speech; no unsupported card-block claim |

## Room risks and fallback ladder

Retry one bounded session after diagnosing transient service errors. On 429, stop
and stagger learners; never load test. A missing voice SDK dependency is a setup
failure, not model incompatibility. A 400 or 404 at agent creation/handshake needs
the service code and selected model recorded privately. Try a documented compatible
Claude deployment in the same project only; do not silently switch to GPT realtime
and call it Claude evidence.

Use previously verified, clearly dated recordings if a service outage prevents a
rerun. Without verified recordings, demonstrate local step 2 only and label it
security-only. Skip the audio segment and state what is missing. Never treat a
text-only answer, synthetic tone, or an agent appearing in the portal as a voice pass.

## Questions for the room

- Where is caller identity established, and which component verifies it?
- What does a queued synthetic ticket prove? What does it not prove?
- Which retained evidence would reveal an assistant falsely claiming a card was blocked?

## Evidence, costs and known issues

Documentation and SDK audited 2026-12-15. Realtime Claude usage is missing for the 17 December run.
Claude-token estimate ceiling USD 0.50, at most four requests shared by the notebook;
voice recognition/synthesis are separate meters. One turn, input <=15 s and output
<=45 s, <=2 model responses, <=120 s. The normally three sent requests include the
sampling-negative request, recorded with zero reported inference tokens on HTTP 400.
No full dollar ceiling is claimed until verified resource rates and a live receipt exist.
Use the [source audit](../../probes/voice-source-audit.md) and
[compatibility matrix](../../compatibility.md). Local fixture identity verification is
not a real authentication provider. English synthetic speech does not validate other
languages, accents, accessibility needs or real contact-centre traffic.

No telephony bindings are created. The agent remains for inspection. Record the exact
created name/version in the private receipt and use the
[cleanup inventory](../../delivery/cleanup.md) for an explicit facilitator-owned review.
