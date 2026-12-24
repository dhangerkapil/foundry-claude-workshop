---
title: Readiness assessment
description: Read-only checks of your Azure and Microsoft Foundry setup with the fsi-workshop assess command. You hold the export and import it into the board.
audience: customer
---

The readiness assessment is available now as a command in the workshop's Python package: `fsi-workshop assess`. It runs on your machine, under your own Azure CLI sign-in, against the tenant and subscription you name. It is optional. With no Azure access, start with the [payment release challenge](../challenge/) instead.

## Run it

From a clone of the [repository](https://github.com/dhangerkapil/foundry-claude-workshop), after the install in [Lab 00: Setup and preflight](https://github.com/dhangerkapil/foundry-claude-workshop/blob/main/00-setup/README.md):

```bash
# 1. Check the command and the export format first: no sign-in, no network, every check SKIP.
fsi-workshop assess --dry-run --json-out agentic-readiness.json

# 2. Then run it against your own non-production scope. Name the tenant and subscription explicitly.
fsi-workshop assess   --tenant <tenant-id>   --subscription <subscription-id>   --resource-group <resource-group>   --account <your-foundry-resource>   --project <project>   --profile workshop   --json-out agentic-readiness.json
```

A dry run is not evidence about your environment. The full option list, the permissions each check needs and how to read the results are in the [assessment guide](https://github.com/dhangerkapil/foundry-claude-workshop/blob/main/docs/delivery/readiness-assessment.md).

## Take it to the board

1. Review the export and redact anything you won't share.
2. On the [workshop board](../board/), choose **Merge with my entries**, then **Import file**.
3. Each finding arrives as notes and a *suggested* status. Every task stays **Not Reviewed** until the room accepts or rejects the suggestion. When an import differs from an owner, a date or a follow-up the room already set, the board keeps the room's value and lists the difference.

## What it checks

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

## What it does and does not do

- It reads configuration only: GET requests, plus Resource Graph and log queries.
- It makes no billable model call unless you pass `--smoke`.
- It sends no telemetry. Every API call it made is listed in the export, and identifiers are hashed.
- The export, `agentic-readiness.json`, stays with you. You review and redact it, then share it if you choose. Importing it into the board fills notes and suggests a status; the room confirms each one.
