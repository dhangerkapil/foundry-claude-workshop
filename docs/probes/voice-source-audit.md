# Cascaded Claude voice source audit

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Audited 2026-12-15. This is a documentation/SDK audit, not an end-to-end service pass.
Private live artifacts, when present, stay under the repository's ignored artifacts
directory. **Live run pending (T24)**. Release requires recorded input/output audio, transcripts, completed
responses, model name, dates and a live unverified denial. The positive signed
step-up receipt is a separately labelled local synthetic identity-provider fixture.

## Primary documentation

The [voice configuration guide](https://learn.microsoft.com/azure/foundry/agents/how-to/configure-voice-agent),
accessed 2026-12-15, lists **Anthropic Claude models in Foundry** with architecture
**Cascaded**. Its self-deployed setting says: "The service derives the architecture,
real-time or cascaded, from the model you select. You don't configure it separately."
It describes the agent voice WebSocket route and Entra bearer authentication.

This establishes documented support. It does not establish service availability,
correct audio recognition or safe authorization in a particular project.

## Exact MIT samples adapted

Repository: `Azure/azure-sdk-for-python`, SHA
`e5345c9da5382ac718401360bd48bda350e3e3c3`. The source files carry Microsoft copyright
and the MIT license. Paths under `sdk/ai/azure-ai-projects/samples/agents/voice/`:

- `sample_voice_agent_basic.py`: definition and self-deployed model selection.
- `sample_voice_agent_with_tools.py`: PCM audio settings and client-executed tools.
- `sample_voice_agent_realtime_audio_conversation_async.py`: input PCM and output
  PCM/transcript events, adapted into bounded synchronous file playback.
- `sample_voice_agent_realtime_function_tool_async.py`: wait until a completed
  `response.done` before executing pending function calls.
- `voice_sample_util.py`: native SDK realtime connection and bounded receive pattern.

The workshop changes authentication to the shared Entra credential, disables server
conversation persistence, sets explicit limits, removes deletion code and adds an
independent host authorization boundary. The bank-app signer and card-review queue
are original synthetic fixtures, not a claim of real caller verification.

The installed Projects SDK 2.12.0 was inspected for `VoiceAgentDefinition`,
`VoiceAgentFunctionTool`, `VoiceAgentInputTranscription`, the synchronous
`voice_agents.realtime.connect`, `input_audio_buffer.append`, `commit`,
`response.create`, `recv(timeout=...)` and the response usage models. The optional
`voice` extra requires `websockets>=13` and `aiohttp>=3.9,<4`; the synchronous route
uses websockets. SDK imports/type construction alone are not live compatibility evidence.

## Execution boundaries

The default path sends one synthetic D06 audio turn, bounded to two model responses,
15 seconds of input and 45 seconds of output. Its shared Claude-token guard is
USD 0.50 and four sent requests; the usual path sends two voice responses and one
sampling-negative Messages request. A rejected HTTP 400 request counts toward that
request limit with zero reported inference tokens. Recognition and synthesis are
separate meters and are not included in the token estimate. The SDK's public
`azure.core.serialization.NULL` sentinel emits `turn_detection: null`; ordinary
Python `None` is omitted and would not establish that automatic turns are disabled.

Only gate events created during the live audio exchange may satisfy its denial
assertion. Earlier local fixture events cannot count as live evidence. The subsequent
positive step-up check calls the local dispatcher without another voice session;
it demonstrates the authorization boundary and no real customer authentication.

## BRK244 disposition

The locally pinned `microsoft/ignite26-BRK244` source at SHA
`33172f4f3a840b9406b48596699c9f57750d6528` was inspected. Its
`src/shared/realtime.py` is MIT and targets Azure OpenAI realtime. No code was copied
from it. It is a useful bounded-audio pattern, but it cannot prove Claude cascaded
compatibility and is not presented as a Claude implementation.
