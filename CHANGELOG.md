# Changelog

All notable changes to this project are documented here.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Compatibility matrix changes - convention

Status changes in `config/compatibility.yaml` (rendered to `docs/compatibility.md`) are logged in the release section where they shipped. Each entry records:

- The capability affected.
- The new status.
- The evidence date and either a primary-source URL or a quoted error string from a reproducible probe.

This exists because the matrix is a living document. Learners who return to a lab after a gap need to know what moved and when.

---

## [Unreleased]

### Added

- [Tidewater payment challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/): predict a release decision, change one input and take the evidence to the board. The browser, Python exercise and customer slides share four cases checked against Lab 57. No Azure account or payment is needed.
- [Customer role-play evidence](docs/delivery/customer-rehearsal.md) for all 62 labs, including incomplete and skipped exercises, with alternatives for facilitators. The [delivery guide](docs/facilitator/README.md) and [take-home](docs/take-home.md) connect sessions A–E to a decision, an owner and a date.

### Fixed

- Board imports retain source-labelled evidence and protect the room's status, owner, target date and follow-up. Importing a suggestion never approves a task.
- Setup checks the configured Azure subscription, tenant and signed-in principal instead of relying on the shared CLI default. A failed prerequisite prevents the preflight model call.
- The hub now lists all 62 labs and the available assessment command. The payment guidance includes exactly $10,000 in the independent-checker rule.

- The site's npm lockfile resolved every package from a private package feed.
  It now uses the public npm registry, which npm maps to a configured mirror at
  install time, and a contract test keeps mirror addresses out of the lockfile.

---

## [0.2.0] - 2026-12-18

The [16 to 18 December validation](WORKSHOP-VALIDATION-REPORT.md) covers
62 notebooks. The 61 accepted exercises include the local exercise in 27,
and the manual dispatch in 50 and the voice responses in 52, both verified
through service logs. Notebook 39 read both procedures over MCP in a
separate basic project, then failed the credit draft's review label check.

On 18 December 2026, `foundry-skills-over-mcp` changed to Partial for Azure.
The [Skills guide](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/skills)
documents the project prerequisites. The [delivery checks](docs/probes/t24-phase2-checkpoint.md#18-december-follow-up)
cover the MCP reads and the failed draft.

### Added

- 26 further notebooks, bringing the generated workshop inventory to 62. New
  lessons cover long-running Claude, tools and MCP skills, knowledge and IQ,
  Agent Framework workflows, hosted and voice agents, evaluation, governance,
  cost controls and the front-door-to-examiner capstone.
- A workshop hub and guide, nine-pillar task board, local JSON/CSV import and
  export, roadmap report and read-only readiness assessment.
- Meridian synthetic datasets D01–D08, a facilitator run sheet for every lab,
  customer and facilitator site editions and editable diagrams.
- Optional direct-Messages validation reservations shared by the client
  factories, plus immutable execution receipts and a report that distinguishes
  current execution evidence, incomplete checks and historical observations.

### Changed

- Current examples and configured model roles use Claude Opus, Sonnet and Haiku
  5.5; GPT controls and judges require GPT-5.5 or later. Older observations remain
  explicitly historical.
- Python environments use locked dependencies, reproducible exports, a separate
  governance environment and startup-hook inspection before governed imports.
- D08 and notebook 58 identify unapproved deployments of approved models as
  `unapproved_deployment`, checked against the synthetic answer key. D08 prices
  remain illustrative. Verify the GPT-5.5 rate against the delivery agreement.

### Fixed

- Notebook 62 now excludes a labelled reviewer aside from the examiner's
  file note. An offline export test covers the change after the live run.
- Updated the contributor reference environment to the Claude 5.5 line-up.
- Hosting detection resolves deployment aliases through actual ARM model,
  version and SKU evidence. Unknown, mixed and contradictory evidence cannot
  produce a hosting match or an observed capability claim.
- Reviewed the exact setuptools 84.2.1 startup-hook variant against its pinned
  wheel; unfamiliar hook content still fails closed.
- Kept synthetic identifiers in safe test ranges: never-issued 9xx SSN areas
  and groups 01–49, published processor test PANs, routing prefix 13 and fictional
  555-0100–555-0199 telephone numbers. Unrelated seeded values stay stable.

### Known issues

- **Notebook 39.** The single live attempt failed: the first credit draft
  reached its 600-token cap without the human-review label. The label-first
  prompt and its offline regression test are committed, but no live run has
  validated them yet. Demonstrate the lab through step 5.
- **Notebooks 50 and 52.** The measured Claude usage comes from the Foundry
  account's diagnostic logs, not from the notebook client. Reading 50's
  dispatch body returned HTTP 403, and the realtime events in 52 carry only
  speech meters. See the [validation report](WORKSHOP-VALIDATION-REPORT.md).
- **Site build dependencies.** `npm audit` reports six moderate advisories,
  all from `css-what` ([GHSA-4x64-245j-54h4](https://github.com/advisories/GHSA-4x64-245j-54h4),
  [GHSA-2xp8-p559-r942](https://github.com/advisories/GHSA-2xp8-p559-r942),
  [GHSA-9j36-46c5-8qff](https://github.com/advisories/GHSA-9j36-46c5-8qff))
  through `css-select`, `svgo`, `astro`, `@astrojs/mdx` and
  `@astrojs/starlight`. They are used only when the static site is built. The
  only fix npm offers is a semver-major Astro change, so the lockfile is
  unchanged.
- Direct Messages budget reservations do not automatically cover remote agent
  loops or CLI subprocesses.

---

## [0.1.0] - 2026-09-02

### Added

- **31 further notebooks**, taking the workshop to **36 notebooks in total**. Beyond the
  original golden path, the repository now ships:
  - `04-documents-and-citations/` - notebooks 14-17: vision and images, PDF document
    blocks, native citations, search-result blocks.
  - `05-model-behaviour/` - notebooks 18-21: thinking and effort, streaming, prompt
    caching measured, token counting and limits.
  - `07-safety-and-evaluation/` - notebooks 26-29: prompt injection, PII and redaction,
    grounding and citation evaluation, refusals and safe completion.
  - `08-claude-agent-sdk/` - notebooks 30-33: Agent SDK on Foundry, custom tools and MCP,
    permissions and hooks, sessions and subagents.
  - `09-foundry-agent-service/` - notebooks 34-36: Claude agents in Foundry Agent Service,
    Toolbox and Skills, hosted agents with a bring-your-own Claude runtime.
- Eleven consolidated concept deep dives, `docs/01-models-and-hosting.md` through
  `docs/11-agent-framework.md`, each carrying a generated capability table and a generated
  notebook list. Those blocks sit between `BEGIN GENERATED` / `END GENERATED` markers and
  are rendered by `scripts/render_matrix.py` and `scripts/render_concepts.py` - do not edit
  them by hand.
- `docs/delivery/cleanup.md` - the artefact inventory, the no-delete rationale, the delete
  calls that are deliberately **not** in the repository, and the soft-delete purge that
  reclaims TPM quota.
- `docs/delivery/lab-tenant.md`, `docs/delivery/cost-model.md` and the facilitator pack
  (`docs/facilitator/`): agenda, demo script, objection handling, architecture briefing,
  feedback form.
- `tests/contract/test_no_delete_policy.py` - fails the build if agent-deletion code is
  committed as live code.
- `src/hosted_agents/` - the two hosted-agent container sources deployed by notebook 36.

### Changed

- **Notebooks are now numbered globally, 01-36, across nine capability folders.** The
  previous per-module numbering (each folder restarting at 01) has gone. A notebook is now
  identified by one number that is unique across the whole repository, and every document
  refers to notebooks by that number or by filename. Folder-relative references such as
  `09-foundry-agent-service/01` no longer resolve to anything.
- `config/lab-catalog.yaml` module IDs (00-24) and notebook numbers (01-36) are **two
  different numbering systems** and must not be conflated. Module IDs are the legacy
  pre-flattening scheme retained for catalog continuity.
- Compatibility matrix vocabulary replaced. Statuses are now **Native**, **Partial**,
  **Preview**, **Conflicting sources**, **Not documented** and **Missing**; the earlier
  `supported` / `unknown` pair is gone. `Not documented` means unverified, not absent.
  100 capabilities are now tracked, 12 of which carry a different status on Hosted on Azure
  than on Hosted on Anthropic.
- The pre-public maker-checker approval ledger module, formerly `ledger.py`, ships as
  `src/fsi_workshop/approvals.py`.
- The pre-public architecture drafts under `docs/architecture/` are consolidated into
  `docs/architecture.md` and `docs/authentication.md`.

### Deprecated

- Nothing yet.

### Removed

- Nothing yet.

### Fixed

- Attendee-facing documentation corrections across the deep dives, governance, delivery,
  facilitator and take-home material: dead folder-relative notebook links, dotted lab
  numbering, dataset paths that pointed at files that were never generated, the stale
  `AZURE_FOUNDRY_ENDPOINT` variable (the shipped locators are `ANTHROPIC_FOUNDRY_BASE_URL`
  and `ANTHROPIC_FOUNDRY_RESOURCE`, which are mutually exclusive), the prompt-cache
  break-even arithmetic, the facilitator agenda totals, and claims that shipped notebooks
  were unbuilt.

---

## 0.1.0-preview - 2026-08-30

This was the local workshop baseline before the repository's first public Git tag.

### Added

- Repository foundation: `README.md`, `LICENSE` (MIT), `NOTICE.md`, `CONTRIBUTING.md`, `.github/SECURITY.md`, `.github/SUPPORT.md`, `CODE_OF_CONDUCT.md`, `.gitignore`, `pyproject.toml`.
- Entra-only preflight CLI (`fsi-workshop preflight`) that validates Entra authentication, endpoint connectivity, model availability, and configuration - with no API keys anywhere in the codebase. Preflight redacts tokens in its own output.
- Shared `fsi_workshop` Python package containing:
  - `config.py` - environment and endpoint configuration loader.
  - `auth.py` - Entra ID credential helpers using `azure-identity`.
  - `budget.py` - per-request and per-session token budget guard.
  - `guardrails.py` - prompt-injection detection, PII detection and redaction helpers (`redact_pii`), groundedness checking, and refusal detection.
  - `ledger.py` - maker-checker approval ledger for any write action. (Renamed to `approvals.py` after this release.)
  - `telemetry.py` - optional Application Insights integration.
- Seeded synthetic workshop dataset generator (`src/fsi_workshop/generate_data.py`): Luhn-valid but fictitious card numbers, `.invalid` email domains, deterministic output from a fixed seed. All data classified as Public.
- Living Claude-on-Foundry compatibility matrix: `config/compatibility.yaml` (source of truth) and `docs/compatibility.md` (generated - do not edit by hand).
- The golden path, five modules:
  - 00-setup: Environment setup and preflight.
  - notebooks 02-05: Basic Claude API calls on Microsoft Foundry with Entra auth.
  - notebooks 06-09: Prompt engineering with domain scenarios.
  - notebooks 22-25: Tool use - read-only domain tools, prompt-injection demonstration.
  - notebooks 10-13: Structured outputs for domain record extraction.
- Unit tests (`tests/unit`), contract tests (`tests/contract`), and smoke tests (`tests/smoke`).
- Architecture, delivery, and governance documentation: `docs/architecture/` (later flattened to `docs/architecture.md` and `docs/authentication.md`), `docs/delivery/`, `docs/governance/`, `docs/accessibility.md`, `docs/references.md`.

### Compatibility matrix - initial status (2026-08-30)

Recorded in the vocabulary of the time (`supported` / `unknown`), which was replaced for the
public 0.1.0 release by Native / Partial / Preview / Conflicting sources / Not documented / Missing.
Read `docs/compatibility.md` for the current status of every row; the list below is history,
not a current statement.

- `claude-opus-5` and `claude-sonnet-5` on Hosted on Azure (East US 2): `supported`.
- Prompt caching: status `unknown` - not yet probed on this endpoint.
- Extended thinking: status `unknown` - not yet probed on this endpoint.
- Citations: status `unknown` - not yet probed on this endpoint.
- Token counting (client-side): `supported`.
- Tool use (single-turn): `supported`.
- Structured outputs (JSON mode): `supported`.
- No Haiku deployment - the workshop's high-volume steps run on `claude-sonnet-5`, which costs approximately twice a Haiku-class model. This is a known limitation.

[Unreleased]: https://github.com/dhangerkapil/foundry-claude-workshop/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/dhangerkapil/foundry-claude-workshop/releases/tag/v0.2.0
[0.1.0]: https://github.com/dhangerkapil/foundry-claude-workshop/releases/tag/v0.1.0
