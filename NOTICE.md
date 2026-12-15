# NOTICE

This repository is an independent teaching asset. It is not an official
Microsoft or Anthropic product, and nothing in it should be read as a support
commitment from either company.

## Third-party software used at runtime

Installed from PyPI as declared dependencies; not vendored into this
repository. Each retains its own licence.

| Package | Publisher | Licence | Used for |
| --- | --- | --- | --- |
| `anthropic` | Anthropic | MIT | Messages API client, Foundry transport |
| `azure-identity` | Microsoft | MIT | Entra ID credential chain and token providers |
| `azure-search-documents` | Microsoft | MIT | Retrieval lab (optional group) |
| `azure-monitor-opentelemetry` | Microsoft | MIT | Telemetry lab (optional group) |
| `pydantic`, `pydantic-settings` | Pydantic Services | MIT | Typed configuration and schemas |
| `PyYAML` | PyYAML contributors | MIT | Model contract and catalogue parsing |
| `rich` | Will McGugan | MIT | Preflight and CLI rendering |
| `httpx` | Encode | BSD-3-Clause | Direct REST probes used in negative tests |
| `jsonschema` | Julian Berman | MIT | Structured-output validation |
| `claude-agent-sdk` | Anthropic | MIT | Agent SDK labs (optional group) |
| `agent-framework`, `agent-framework-anthropic` | Microsoft | MIT | Agent Framework labs (optional, prerelease) |

## Adapted material

Anything derived from an upstream sample is recorded here with the upstream
source and licence. Adaptation means the structure or approach was reused; the
example scenarios, data, and teaching narrative are original to this repository.

| Local path | Upstream source | Licence | Nature of adaptation |
| --- | --- | --- | --- |
| `src/fsi_workshop/research_harness.py`, `13-agent-framework-and-workflows/skills/concentration-risk/`, notebook 47 | `microsoft/agent-framework`, `python/samples/02-agents/harness/build_your_own_claw/claw_step03_scaling_capabilities.py` and `python/samples/02-agents/harness/build_your_own_claw/skills/risk-scoring/` (its SKILL.md, references/risk-bands.md and scripts/risk_score.py files upstream, adapted rather than vendored: <https://github.com/microsoft/agent-framework/tree/b9385bb774ec1d3a19d736606c38618cc4c75f21/python/samples/02-agents/harness/build_your_own_claw/skills/risk-scoring>), SHA `b9385bb774ec1d3a19d736606c38618cc4c75f21` | MIT (Microsoft Corporation) | `create_harness_agent` with file skills and an approval-required action tool; HHI score and bands reused. Rewritten for a wealth desk: no skill scripts, web search, shell, memory or background agents; the action tool only records a proposal for the advisor |

When a hosted-agent implementation is added it will adapt
`microsoft-foundry/foundry-samples` `samples/python/hosted-agents/bring-your-own/invocations/claude-agent-sdk`
(MIT). That row must be filled in at the same commit that adds the code, and
the upstream `ANTHROPIC_MODEL` default must be overridden - the sample pins an
Anthropic-hosted-only model that returns an error on a Hosted-on-Azure resource.

## Data

All data under `data/synthetic/` is generated for teaching. It contains no real
customers, accounts, claims, transactions, or filings. Names, identifiers, and
balances are fabricated and any resemblance to a real person or institution is
coincidental. See `docs/governance/data-handling.md`.

## Trademarks

Microsoft, Azure, and Microsoft Foundry are trademarks of the Microsoft group of
companies. Claude and Anthropic are trademarks of Anthropic PBC. Use of these
names is descriptive and does not imply endorsement.

## Documentation quotations

Capability claims in `docs/compatibility/` cite primary Microsoft Learn and
Anthropic documentation by URL and retrieval date rather than reproducing the
source text, except for short factual error strings returned by the live API,
which are reproduced verbatim so learners can match them against what they see.
