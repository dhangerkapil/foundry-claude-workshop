---
title: Readiness assessment
description: Read-only checks of your Azure and Microsoft Foundry setup, with an export you hold. Coming in the next release.
audience: customer
---

:::note[Coming soon]
The `fsi-workshop assess` command is being built. Until it ships, run the existing preflight in [Lab 00: Setup and preflight](https://github.com/dhangerkapil/foundry-claude-workshop/blob/main/00-setup/README.md).
:::

## What it will check

| Group | Checks | Examples |
|---|---|---|
| Foundation | RA-F01 to RA-F08 | Account and project; Claude in the region; Claude 5.5 deployments; hosting type; SKU and data zone; quota headroom; Marketplace terms; soft-deleted accounts holding quota |
| Identity | RA-I01 to RA-I04 | Entra-only auth; human RBAC; agent runtime identities; agent inventory and sponsors |
| Network | RA-N01 to RA-N03 | Public access and private endpoints; outbound access; hosted-agent egress policy |
| Safety | RA-S01 | Content-safety coverage, with the Claude gap stated |
| Governance | RA-G01 to RA-G05 | Approved-models policy; baseline policies; tool and agent-kind policies; AI gateway with token limits; cost tags |
| Observability | RA-O01 to RA-O04 | Application Insights; GenAI spans; diagnostic settings; alerts |
| Retrieval | RA-R01 to RA-R02 | Search service posture; permission filters on agent indexes |
| Other | RA-K01, RA-C01, RA-T01, RA-T02, RA-E01 | Key Vault; budgets; Defender for AI; SIEM connectors; evaluation and red-team evidence |

## What it will and will not do

- It reads configuration only: GET requests, plus Resource Graph and log queries.
- It makes no billable model call unless you pass `--smoke`.
- It sends no telemetry. Every API call it made is listed in the export, and identifiers are hashed.
- The export, `agentic-readiness.json`, stays with you. You review and redact it, then share it if you choose. Importing it into the board fills notes and suggests a status; the room confirms each one.
