# Foundry SDK 2.12 migration (T7)

The approved upgrade plan's `p2-ai-projects-2-12` item is implemented within
the Foundry helper, its two provisioning scripts, focused tests and the code
examples in `docs/10-foundry-agent-service.md`.

| Acceptance criterion | Deliverable and verification |
| --- | --- |
| Skills use the GA operation group; an unreadable version is not reported as ready | `foundry_agents.py`; fake-client read/timeout tests; a small live create/read probe |
| Toolbox versions are explicitly promoted, and unchanged resources can be reused | Helper and provisioning script; fake-client tests for creation, reuse and promotion |
| Prompt agents have an explicit endpoint version and use the agent-bound Responses client | Helper; fake-client request/cleanup tests; one small Sonnet or Haiku 5.5 invocation, no load test; stop and back off on 429 |
| Hosted definitions use Python 3.13, remote build and Responses 2.0.0, with optional RAI and egress configuration | Helper and deployment script; offline payload and repeat-deployment tests |
| Preview opt-in is limited to SDK operations that still require it | Installed 2.12 source inspection and fake-client tests |
| New resources use `fsiws-` and `purpose=fsi-workshop` metadata; no deletion implementation is introduced | Scoped diff and no-delete contract gate; resource receipt supplied to the cleanup-inventory task; skills put metadata in SKILL.md because top-level tags are unsupported |
| SDK samples are checked without importing their stale invocation or teardown paths | Independently implemented code; no sample code copied and no new NOTICE attribution required; sample sources listed below |
| Code examples distinguish SDK and service maturity | `.skills` is GA in SDK 2.12; Learn still labels Skills preview and shows the removed `.beta.skills` path |
| Skill creation and zero-match toolbox search are re-probed honestly | Sanitized `foundry-*.md` evidence, with raw receipts only in ignored `.artifacts/t7/` |
| Shared-tree work remains isolated | Only assigned paths committed; required repository gates and an identifier scan |

Sequence: inspect installed SDK contracts; implement and test the helpers and
scripts; perform bounded additive probes with the mapped environment; add
current code examples and sanitized evidence; run gates; commit scoped paths;
request independent AgentBus review and address findings.

Hosted deployment, RAI enforcement and egress enforcement are not live-tested by
this task. The assigned live check is limited to a skill, toolbox, prompt agent
and zero-match tool-search probe. Their configuration support must therefore be
labelled separately from runtime evidence.

Contract references: the approved Azure SDK source at
`e5345c9da5382ac718401360bd48bda350e3e3c3`, under
`sdk/ai/azure-ai-projects/samples/`: `skills/sample_skills_crud.py`,
`skills/sample_skills_upload_and_download.py`,
`toolboxes/sample_toolboxes_crud.py`,
`agents/tools/sample_toolboxes_with_search.py`,
`hosted_agents/sample_create_hosted_agent_from_code.py`, and `util.py`.
The installed 2.12 wheel is also inspected. Some samples still use
`extra_body={"agent_reference": ...}`; the workshop uses the explicit endpoint
and agent-bound client sequence instead. No sample teardown is copied.
