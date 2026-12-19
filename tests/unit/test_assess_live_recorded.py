"""Genuine projected read-only response recordings, captured 2026-12-15T14:44:50.381828+00:00.

Provenance: this repository's private T14 recheck.py records HTTP 200 GET response
envelopes from its mapped workshop environment. The inline fixture contains the
exact UTC capture times, API versions, input hashes and projection description.
No gitignored files are needed at test runtime. This is dated configuration
evidence, not a claim that the environment meets all workshop readiness checks.

All agent/version, role and policy pages/rows are retained after projection.
Models and usage retain every Claude-relevant row plus one unrelated shape
example per original page; these are marked excerpts, not complete catalogs.
Identifiers are consistent synthetic aliases, including cursor delimiters and
numeric version suffix grammar. Original cursor lengths remain metadata.
Only continuation hosts/paths are rebound to this fixture's synthetic target;
the recorded query values and all original response envelope keys remain.
Unrecorded operations return an explicitly synthetic 403, never invented data.
No requests, sign-ins, inference, or other network operations occur in this test.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from copy import deepcopy
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qsl, urlsplit, urlunsplit

import pytest

from fsi_workshop import assess

RECORDING = json.loads(r"""{
  "captureSha256": "93cbacfc53b311cd52ef1bf8f7922157384c02e53b5f4a9b770e1d6ab590e9a5",
  "expectedChecks": {
    "RA-F01": {
      "detail": "Account and project read; provisioning succeeded.",
      "status": "PASS"
    },
    "RA-F02": {
      "detail": "Regional Claude offerings: 48.",
      "status": "PASS"
    },
    "RA-F03": {
      "detail": "Claude 5.5 tiers present: 3 of 3.",
      "status": "PASS"
    },
    "RA-F04": {
      "detail": "Hosting from model.version: Azure=6; Anthropic=1; unknown=0.",
      "status": "WARN"
    },
    "RA-F05": {
      "detail": "Recognized SKU metadata on 7/7 Claude deployments. Confirm data zone and processing terms with the residency owner.",
      "status": "MANUAL"
    },
    "RA-F06": {
      "detail": "Claude quota pools read: 31. At least one pool has no headroom.",
      "status": "FAIL"
    },
    "RA-I01": {
      "detail": "Local authentication disabled.",
      "status": "PASS"
    },
    "RA-I03": {
      "detail": "Direct account-scope Foundry User grant not established. Check project scope, groups, inheritance, conditions and runtime identity separately.",
      "status": "MANUAL"
    },
    "RA-I04": {
      "detail": "Project agents inventoried: 119. Entra Agent ID and sponsor ownership require an IAM review; no directory-wide scan performed.",
      "status": "MANUAL"
    },
    "RA-N03": {
      "detail": "Hosted version definitions visible: 163; missing/dangling rai_config: 153. References alone do not prove egress enforcement; inspect each deployed version and test blocked destinations.",
      "status": "FAIL"
    },
    "RA-S01": {
      "detail": "Claude deployment-time filtering coverage differs from GPT. Review application input/output screening, prompt-injection defenses and negative tests; platform configuration alone is insufficient.",
      "status": "WARN"
    }
  },
  "liveReportGeneratedAt": "2026-12-15T14:44:50.362702+00:00",
  "liveReportSha256": "58103a7a4f6940d8d602a8b12d908ecc0fb428da175f486eab1a45b1a780232b",
  "pages": [
    {
      "apiVersion": "2025-06-01",
      "body": {
        "location": "eastus2",
        "properties": {
          "disableLocalAuth": true,
          "provisioningState": "Succeeded",
          "publicNetworkAccess": "Enabled"
        },
        "sku": {
          "name": "id0001"
        }
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "account",
      "page": 1,
      "recordedAt": "2026-12-15T14:44:21.540306+00:00"
    },
    {
      "apiVersion": "2025-06-01",
      "body": {
        "location": "eastus2",
        "properties": {
          "provisioningState": "Succeeded"
        }
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "project",
      "page": 1,
      "recordedAt": "2026-12-15T14:44:21.703747+00:00"
    },
    {
      "apiVersion": "2025-06-01",
      "body": {
        "value": [
          {
            "kind": "OpenAI",
            "model": {
              "format": "OpenAI",
              "name": "id0003",
              "version": "id0005"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-4-5",
              "version": "id0290"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-haiku-4-5",
              "version": "id0292"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-haiku-4-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-5",
              "version": "id0294"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-6",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-4-6",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-fable-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-7",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-8",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-8",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-fable-5-1",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-5-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-5-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-haiku-5-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-haiku-5-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5-5-fast",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-fable-5-2-fast",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "AIServices",
            "model": {
              "format": "Anthropic",
              "name": "claude-fable-5-2",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-4-5",
              "version": "id0290"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-haiku-4-5",
              "version": "id0292"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-haiku-4-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-5",
              "version": "id0294"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-6",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-4-6",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-fable-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-7",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-8",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-4-8",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-fable-5-1",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-5-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-sonnet-5-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-haiku-5-5",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-haiku-5-5",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-opus-5-5-fast",
              "version": "2"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-fable-5-2-fast",
              "version": "1"
            },
            "skuName": "id0007"
          },
          {
            "kind": "id0512",
            "model": {
              "format": "Anthropic",
              "name": "claude-fable-5-2",
              "version": "1"
            },
            "skuName": "id0007"
          }
        ]
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "models",
      "originalItemCount": 484,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:22.230365+00:00",
      "retainedItemCount": 49,
      "retention": "Excerpt: every Claude-relevant row plus one unrelated shape example per original page"
    },
    {
      "apiVersion": "2025-06-01",
      "body": {
        "value": [
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0035-id0036-id0040-id0043",
                "version": "1"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0035-id0036-id0040-id0041",
                "version": "1"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0035-id0036-id0037-id0038",
                "version": "2"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Anthropic",
                "name": "claude-opus-5",
                "version": "2"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0160-id0173",
                "version": "id0122-id0100-id0030"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Anthropic",
                "name": "claude-sonnet-4-6",
                "version": "1"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Anthropic",
                "name": "claude-opus-5-5",
                "version": "2"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0160-id0161",
                "version": "id0122-id0100-id0184"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0063-id0064",
                "version": "id0029-id0024-id0022"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Microsoft",
                "name": "id0471-id0472-id0076",
                "version": "1"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "DataZoneStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Anthropic",
                "name": "claude-opus-5-5",
                "version": "2"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "DataZoneStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Microsoft",
                "name": "id0471-id0472-id0076.id0076",
                "version": "1"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0160.id0076-id0161",
                "version": "id0122-id0100-id0188"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "id0476.id0477",
                "name": "id0479-id0489-id0304-id0320",
                "version": "id0122-id0024-id0125"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "DataZoneStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "id0476.id0477",
                "name": "id0479-id0480-id0115.id0089-id0320",
                "version": "id0122-id0024-id0125"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "id0476.id0477",
                "name": "id0479-id0480-id0115.id0089-id0372",
                "version": "id0122-id0024-id0125"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "id0476.id0477",
                "name": "id0479-id0354-id0483-id0484",
                "version": "id0122-id0024-id0125"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "id0476.id0477",
                "name": "id0479-id0354-id0483-id0484-id0485",
                "version": "id0122-id0024-id0125"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0083-id0115.id0089-id0179",
                "version": "id0122-id0100-id0016"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0160-id0164",
                "version": "id0122-id0100-id0184"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Anthropic",
                "name": "claude-sonnet-5-5",
                "version": "2"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Anthropic",
                "name": "claude-sonnet-5",
                "version": "2"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0089.id0075",
                "version": "id0122-id0030-id0013"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0089.id0075-id0019",
                "version": "id0122-id0030-id0048"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0089.id0075-id0081",
                "version": "id0122-id0030-id0048"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "Anthropic",
                "name": "claude-haiku-5-5",
                "version": "2"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          },
          {
            "properties": {
              "model": {
                "format": "OpenAI",
                "name": "id0009-id0089.id0089",
                "version": "id0122-id0056-id0130"
              },
              "provisioningState": "Succeeded"
            },
            "sku": {
              "name": "GlobalStandard"
            }
          }
        ]
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "deployments",
      "originalItemCount": 27,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:22.740954+00:00",
      "retainedItemCount": 27,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "2025-06-01",
      "body": {
        "value": [
          {
            "currentValue": 0,
            "limit": 100,
            "name": {
              "localizedValue": "id0519 id0520 id0521 id0522",
              "value": "id0516.id0517"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 0,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1135 id0577.id0802",
              "value": "AIServices.GlobalStandard.claude-sonnet-4-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 315,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1137 id0577.id0802",
              "value": "AIServices.GlobalStandard.claude-haiku-4-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 315,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1137 id0577.id0802",
              "value": "AIServices.GlobalStandard.claude-haiku-4-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0577.id0747",
              "value": "AIServices.GlobalStandard.claude-opus-4-1"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0577.id0802",
              "value": "AIServices.GlobalStandard.claude-opus-4-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0577.id0920",
              "value": "AIServices.GlobalStandard.claude-opus-4-6"
            },
            "unit": "Count"
          },
          {
            "currentValue": 80,
            "limit": 315,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1135 id0577.id0920",
              "value": "AIServices.GlobalStandard.claude-sonnet-4-6"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 500,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1135 id0802",
              "value": "AIServices.GlobalStandard.claude-sonnet-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 500,
            "limit": 500,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1135 id0802",
              "value": "AIServices.GlobalStandard.claude-sonnet-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 167,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1135 id0802",
              "value": "AIServices.DataZoneStandard.claude-sonnet-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 500,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1145 id0802",
              "value": "AIServices.GlobalStandard.claude-fable-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0577.id1147",
              "value": "AIServices.GlobalStandard.claude-opus-4-7"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0577.id1149",
              "value": "AIServices.GlobalStandard.claude-opus-4-8"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0577.id1149",
              "value": "AIServices.GlobalStandard.claude-opus-4-8.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 52,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0577.id1149",
              "value": "AIServices.DataZoneStandard.claude-opus-4-8.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0802",
              "value": "AIServices.GlobalStandard.claude-opus-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 157,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0802",
              "value": "AIServices.GlobalStandard.claude-opus-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 52,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0802",
              "value": "AIServices.DataZoneStandard.claude-opus-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 500,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1145 id0802.id0747",
              "value": "AIServices.GlobalStandard.claude-fable-5-1"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0802.id0802",
              "value": "AIServices.GlobalStandard.claude-opus-5-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 157,
            "limit": 157,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0802.id0802",
              "value": "AIServices.GlobalStandard.claude-opus-5-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 52,
            "limit": 52,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0802.id0802",
              "value": "AIServices.DataZoneStandard.claude-opus-5-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 500,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1135 id0802.id0802",
              "value": "AIServices.GlobalStandard.claude-sonnet-5-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 500,
            "limit": 500,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1135 id0802.id0802",
              "value": "AIServices.GlobalStandard.claude-sonnet-5-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 167,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1135 id0802.id0802",
              "value": "AIServices.DataZoneStandard.claude-sonnet-5-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 315,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1137 id0802.id0802",
              "value": "AIServices.GlobalStandard.claude-haiku-5-5"
            },
            "unit": "Count"
          },
          {
            "currentValue": 50,
            "limit": 315,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1137 id0802.id0802",
              "value": "AIServices.GlobalStandard.claude-haiku-5-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 105,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1137 id0802.id0802",
              "value": "AIServices.DataZoneStandard.claude-haiku-5-5.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 63,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0802.id0802 id1158",
              "value": "AIServices.GlobalStandard.claude-opus-5-5-fast.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 21,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1139 id0802.id0802 id1158",
              "value": "AIServices.DataZoneStandard.claude-opus-5-5-fast.Azure"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 200,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1145 id0802.id0723 id1158",
              "value": "AIServices.GlobalStandard.claude-fable-5-2-fast"
            },
            "unit": "Count"
          },
          {
            "currentValue": 0,
            "limit": 500,
            "name": {
              "localizedValue": "id0558 id0546 id0547 (id0559) - id1134 id1145 id0802.id0723",
              "value": "AIServices.GlobalStandard.claude-fable-5-2"
            },
            "unit": "Count"
          }
        ]
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "usage",
      "originalItemCount": 335,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:23.025333+00:00",
      "retainedItemCount": 33,
      "retention": "Excerpt: every Claude-relevant row plus one unrelated shape example per original page"
    },
    {
      "apiVersion": "2022-04-01",
      "body": {
        "value": [
          {
            "properties": {
              "condition": null,
              "principalId": "id1320-id1321-id1322-id1323-id1324",
              "principalType": "User",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1336-id1337-id1338-id1339-id1340",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1320-id1321-id1322-id1323-id1324",
              "principalType": "User",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1342-id1343-id1344-id1345-id1346",
              "principalType": "User",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1354/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1365-id1366-id1367-id1368-id1369",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1373-id1374-id1375-id1376-id1377",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1373-id1374-id1375-id1376-id1377",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1385-id1386-id1387-id1388-id1389",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1391-id1392-id1393-id1394-id1395",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1391-id1392-id1393-id1394-id1395",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1385-id1386-id1387-id1388-id1389",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1391-id1392-id1393-id1394-id1395",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1391-id1392-id1393-id1394-id1395",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1397-id1398-id1399-id1400-id1401",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1373-id1374-id1375-id1376-id1377",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1397-id1398-id1399-id1400-id1401",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1403-id1404-id1405-id1406-id1407",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1373-id1374-id1375-id1376-id1377",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1403-id1404-id1405-id1406-id1407",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1342-id1343-id1344-id1345-id1346",
              "principalType": "User",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1342-id1343-id1344-id1345-id1346",
              "principalType": "User",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1409-id1410-id1411-id1412-id1413",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1415-id1416-id1417-id1418-id1419",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1409-id1410-id1411-id1412-id1413",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1409-id1410-id1411-id1412-id1413",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1409-id1410-id1411-id1412-id1413",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1403-id1404-id1405-id1406-id1407",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1421-id1422-id1423-id1424-id1425",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1421-id1422-id1423-id1424-id1425",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1403-id1404-id1405-id1406-id1407",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1427-id1428-id1429-id1430-id1431",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1403-id1404-id1405-id1406-id1407",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1433-id1434-id1435-id1436-id1437",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1403-id1404-id1405-id1406-id1407",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1433-id1434-id1435-id1436-id1437",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1439-id1440-id1441-id1442-id1443",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1445-id1446-id1447-id1448-id1449",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1342-id1343-id1344-id1345-id1346",
              "principalType": "User",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1403-id1404-id1405-id1406-id1407",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1451-id1452-id1453-id1454-id1455",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1457-id1458-id1459-id1460-id1461",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1463-id1464-id1465-id1466-id1467",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1469-id1470-id1471-id1472-id1473",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1469-id1470-id1471-id1472-id1473",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1475-id1476-id1477-id1478-id1479",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1475-id1476-id1477-id1478-id1479",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1481-id1482-id1483-id1484-id1485",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1481-id1482-id1483-id1484-id1485",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1487-id1488-id1489-id1490-id1491",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1487-id1488-id1489-id1490-id1491",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1493-id1494-id1495-id1496-id1497",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1499-id1500-id1501-id1502-id1503",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357/id1358/id1359.id1360/id1361/id1356-id1357/id1362/id1363-id1356"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1505-id1506-id1507-id1508-id1509",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1511-id1512-id1513-id1514-id1515",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1517-id1518-id1519-id1520-id1521",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1523-id1524-id1525-id1526-id1527",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1529-id1530-id1531-id1532-id1533",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1529-id1530-id1531-id1532-id1533",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1379-id1380-id1381-id1382-id1383",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1529-id1530-id1531-id1532-id1533",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1403-id1404-id1405-id1406-id1407",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1535-id1536-id1537-id1538-id1539",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/synthetic-recording-group/providers/Microsoft.CognitiveServices/accounts/synthetic-recording-account"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1541-id1542-id1543-id1544-id1545",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1548-id1549-id1550-id1551-id1552",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1554-id1555-id1556-id1557-id1558",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1560-id1561-id1562-id1563-id1564",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1566-id1567-id1568-id1569-id1570",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1572-id1573-id1574-id1575-id1576",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1566-id1567-id1568-id1569-id1570",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1578-id1579-id1580-id1581-id1582",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1566-id1567-id1568-id1569-id1570",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1560-id1561-id1562-id1563-id1564",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1584-id1585-id1586-id1587-id1588",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1590-id1591-id1592-id1593-id1594",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1566-id1567-id1568-id1569-id1570",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1596-id1597-id1598-id1599-id1600",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1602-id1603-id1604-id1605-id1606",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1608-id1609-id1610-id1611-id1612",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1602-id1603-id1604-id1605-id1606",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1614-id1615-id1616-id1617-id1618",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1584-id1585-id1586-id1587-id1588",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1620-id1621-id1622-id1623-id1624",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1584-id1585-id1586-id1587-id1588",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1626-id1627-id1628-id1629-id1630",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1342-id1343-id1344-id1345-id1346",
              "principalType": "User",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1632-id1633-id1634-id1635-id1636",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1342-id1343-id1344-id1345-id1346",
              "principalType": "User",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1584-id1585-id1586-id1587-id1588",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1638-id1639-id1640-id1641-id1642",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1644-id1645-id1646-id1647-id1648",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1650-id1651-id1652-id1653-id1654",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1644-id1645-id1646-id1647-id1648",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1656-id1657-id1658-id1659-id1660",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1644-id1645-id1646-id1647-id1648",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1662-id1663-id1664-id1665-id1666",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1342-id1343-id1344-id1345-id1346",
              "principalType": "User",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1566-id1567-id1568-id1569-id1570",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1669-id1670-id1671-id1672-id1673",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1566-id1567-id1568-id1569-id1570",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1675-id1676-id1677-id1678-id1679",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1681-id1682-id1683-id1684-id1685",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1687-id1688-id1689-id1690-id1691",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1693-id1694-id1695-id1696-id1697",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1687-id1688-id1689-id1690-id1691",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353/id1371/id1355-id1356-id1357"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1554-id1555-id1556-id1557-id1558",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1699-id1700-id1701-id1702-id1703",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1566-id1567-id1568-id1569-id1570",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1699-id1700-id1701-id1702-id1703",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1517-id1518-id1519-id1520-id1521",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1705-id1706-id1707-id1708-id1709",
              "scope": "/id1348/id1349-id1350-id1351-id1352-id1353"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1711-id1712-id1713-id1714-id1715",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1725-id1726-id1727-id1728-id1729",
              "scope": "/id1358/id1359.id1717/id1718/id1719-id1720-id1721-id1722-id1723"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1731-id1732-id1733-id1734-id1735",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1632-id1633-id1634-id1635-id1636",
              "scope": "/id1358/id1359.id1717/id1718/id1719-id1720-id1721-id1722-id1723"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1737-id1738-id1483-id1739-id1740",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1746-id1747-id1748-id1749-id1750",
              "scope": "/id1358/id1742.id1743/id1744/id1719-id1720-id1721-id1722-id1723"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1737-id1738-id1483-id1739-id1740",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1725-id1726-id1727-id1728-id1729",
              "scope": "/id1358/id1742.id1743/id1744/id1719-id1720-id1721-id1722-id1723"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1737-id1738-id1483-id1739-id1740",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1752-id1753-id1754-id1755-id1756",
              "scope": "/id1358/id1742.id1743/id1744/id1719-id1720-id1721-id1722-id1723"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1758-id1759-id1760-id1761-id1762",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1632-id1633-id1634-id1635-id1636",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1770-id1771-id1772-id1773-id1774",
              "principalType": "Group",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1782-id1783-id1784-id1785-id1786",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1788-id1789-id1790-id1791-id1792",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1782-id1783-id1784-id1785-id1786",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1794-id1795-id1796-id1797-id1798",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1782-id1783-id1784-id1785-id1786",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1800-id1801-id1802-id1803-id1804",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1782-id1783-id1784-id1785-id1786",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1806-id1807-id1808-id1809-id1810",
              "principalType": "Group",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1812-id1813-id1814-id1815-id1816",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1818-id1819-id1820-id1821-id1822",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1824-id1825-id1826-id1827-id1828",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1632-id1633-id1634-id1635-id1636",
              "scope": "/id1358/id1359.id1717/id1718/id1764-id1765-id1766-id1767-id1768"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1830-id1831-id1832-id1833-id1834",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1842-id1843-id1844-id1845-id1846",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1752-id1753-id1754-id1755-id1756",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1848-id1849-id1850-id1851-id1852",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1854-id1855-id1856-id1857-id1858",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1860-id1861-id1862-id1863-id1864",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1866-id1867-id1868-id1869-id1870",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1872-id1873-id1874-id1875-id1876",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1860-id1861-id1862-id1863-id1864",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1818-id1819-id1820-id1821-id1822",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1878-id1879-id1880-id1881-id1882",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1884-id1885-id1886-id1887-id1888",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1878-id1879-id1880-id1881-id1882",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/53ca6127-db72-4b80-b1b0-d745d6d5456d",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1878-id1879-id1880-id1881-id1882",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1776-id1777-id1778-id1779-id1780",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          },
          {
            "properties": {
              "condition": null,
              "principalId": "id1890-id1891-id1892-id1893-id1894",
              "principalType": "ServicePrincipal",
              "roleDefinitionId": "/id1326/id1327-id1328-id1329-id1330-id1331/id1332/id1333.id1334/id1335/id1896-id1897-id1898-id1899-id1900",
              "scope": "/id1358/id1359.id1717/id1718/id1836-id1837-id1838-id1839-id1840"
            }
          }
        ]
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "roles",
      "originalItemCount": 99,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:26.265451+00:00",
      "retainedItemCount": 99,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "id": "id1902-id1903-id1904-id1905-id1906",
            "name": "id1902-id1903-id1904-id1905-id1906"
          },
          {
            "id": "id1902-id1903-id1908-id1909",
            "name": "id1902-id1903-id1908-id1909"
          },
          {
            "id": "id1902-id1903-id1911-id1912",
            "name": "id1902-id1903-id1911-id1912"
          },
          {
            "id": "id1902-id1903-id1904-id1914-id1915",
            "name": "id1902-id1903-id1904-id1914-id1915"
          },
          {
            "id": "id1902-id1903-id1904-id1905",
            "name": "id1902-id1903-id1904-id1905"
          },
          {
            "id": "id1902-id1903-id1918-id1919",
            "name": "id1902-id1903-id1918-id1919"
          },
          {
            "id": "id1902-id1903-id1918-id1912",
            "name": "id1902-id1903-id1918-id1912"
          },
          {
            "id": "id1902-id1903-id1922-id1914-id1915",
            "name": "id1902-id1903-id1922-id1914-id1915"
          },
          {
            "id": "id1902-id1903-id1922-id1905",
            "name": "id1902-id1903-id1922-id1905"
          },
          {
            "id": "id1902-id1925-id1926-id1927",
            "name": "id1902-id1925-id1926-id1927"
          },
          {
            "id": "id1929-id1930-id1931",
            "name": "id1929-id1930-id1931"
          },
          {
            "id": "id1933-id1934",
            "name": "id1933-id1934"
          },
          {
            "id": "id1936-id1937",
            "name": "id1936-id1937"
          },
          {
            "id": "id1939-id1940-id1905",
            "name": "id1939-id1940-id1905"
          },
          {
            "id": "id1942-id1940-id1905",
            "name": "id1942-id1940-id1905"
          },
          {
            "id": "id1944-id1905-id1945",
            "name": "id1944-id1905-id1945"
          },
          {
            "id": "id1947-id1948",
            "name": "id1947-id1948"
          },
          {
            "id": "id1947-id1940",
            "name": "id1947-id1940"
          },
          {
            "id": "id1951-id1952-id1953-id1948",
            "name": "id1951-id1952-id1953-id1948"
          },
          {
            "id": "id1951-id1942-id1905",
            "name": "id1951-id1942-id1905"
          }
        ],
        "first_id": "id1902-id1903-id1904-id1905-id1906",
        "has_more": true,
        "last_id": "id1951-id1942-id1905"
      },
      "cursorShape": {
        "colonSuffixIsDigits": false,
        "hasColon": false,
        "length": 17,
        "strictNamePattern": true,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "agents",
      "originalItemCount": 20,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:26.976185+00:00",
      "retainedItemCount": 20,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "id": "id1951-id1952-id1940",
            "name": "id1951-id1952-id1940"
          },
          {
            "id": "id1957-id1905",
            "name": "id1957-id1905"
          },
          {
            "id": "id1951-id1942-id1959",
            "name": "id1951-id1942-id1959"
          },
          {
            "id": "id1961-id1962-id1905",
            "name": "id1961-id1962-id1905"
          },
          {
            "id": "id1939-id1964-id1965-id1966",
            "name": "id1939-id1964-id1965-id1966"
          },
          {
            "id": "id1942-id1964-id1965-id1966",
            "name": "id1942-id1964-id1965-id1966"
          },
          {
            "id": "id1942-id1940-id1969",
            "name": "id1942-id1940-id1969"
          },
          {
            "id": "id1942-id1940",
            "name": "id1942-id1940"
          },
          {
            "id": "id1942-id1940-id1972",
            "name": "id1942-id1940-id1972"
          },
          {
            "id": "id1974-id1975-id1976-id1977",
            "name": "id1974-id1975-id1976-id1977"
          },
          {
            "id": "id1979-id1980-id1981-id1982",
            "name": "id1979-id1980-id1981-id1982"
          },
          {
            "id": "id1914-id1984-id1985",
            "name": "id1914-id1984-id1985"
          },
          {
            "id": "id1987-id1905-id1988",
            "name": "id1987-id1905-id1988"
          },
          {
            "id": "id1990-id1991-id1992-id1993",
            "name": "id1990-id1991-id1992-id1993"
          },
          {
            "id": "id1990-id1995-id1996",
            "name": "id1990-id1995-id1996"
          },
          {
            "id": "id1990-id1995-id1998",
            "name": "id1990-id1995-id1998"
          },
          {
            "id": "id1990-id1995-id2000",
            "name": "id1990-id1995-id2000"
          },
          {
            "id": "id1990-id1995-id1993-id2002",
            "name": "id1990-id1995-id1993-id2002"
          },
          {
            "id": "id1990-id2004-id1992-id1993",
            "name": "id1990-id2004-id1992-id1993"
          },
          {
            "id": "id1990-id2006-id1996",
            "name": "id1990-id2006-id1996"
          }
        ],
        "first_id": "id1951-id1952-id1940",
        "has_more": true,
        "last_id": "id1990-id2006-id1996"
      },
      "cursorShape": {
        "colonSuffixIsDigits": false,
        "hasColon": false,
        "length": 18,
        "strictNamePattern": true,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "agents",
      "originalItemCount": 20,
      "page": 2,
      "recordedAt": "2026-12-15T14:44:27.214704+00:00",
      "retainedItemCount": 20,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "id": "id1990-id2006-id1998",
            "name": "id1990-id2006-id1998"
          },
          {
            "id": "id1990-id2006-id2000",
            "name": "id1990-id2006-id2000"
          },
          {
            "id": "id1990-id2006-id1993-id2002",
            "name": "id1990-id2006-id1993-id2002"
          },
          {
            "id": "id1990-id2011-id1905-id1926",
            "name": "id1990-id2011-id1905-id1926"
          },
          {
            "id": "id1990-id2011-id2002",
            "name": "id1990-id2011-id2002"
          },
          {
            "id": "id1990-id1993-id2014",
            "name": "id1990-id1993-id2014"
          },
          {
            "id": "id1990-id2016-id2017-id2018",
            "name": "id1990-id2016-id2017-id2018"
          },
          {
            "id": "id1990-id1998-id2020",
            "name": "id1990-id1998-id2020"
          },
          {
            "id": "id1990-id2002-id2000",
            "name": "id1990-id2002-id2000"
          },
          {
            "id": "id1927-id2023-id2024",
            "name": "id1927-id2023-id2024"
          },
          {
            "id": "id1927-id2023-id2026",
            "name": "id1927-id2023-id2026"
          },
          {
            "id": "id1927-id2023-id2028",
            "name": "id1927-id2023-id2028"
          },
          {
            "id": "id1927-id2030-id2023-id1922",
            "name": "id1927-id2030-id2023-id1922"
          },
          {
            "id": "id1927-id2030-id2032-id2033",
            "name": "id1927-id2030-id2032-id2033"
          },
          {
            "id": "id1927-id2030-id2020-id2035",
            "name": "id1927-id2030-id2020-id2035"
          },
          {
            "id": "id1927-id2030-id2037",
            "name": "id1927-id2030-id2037"
          },
          {
            "id": "id1927-id2039-id1914-id2040",
            "name": "id1927-id2039-id1914-id2040"
          },
          {
            "id": "id1927-id2039-id2042-id1906-id2043",
            "name": "id1927-id2039-id2042-id1906-id2043"
          },
          {
            "id": "id1990-id2042-id1972-id1905",
            "name": "id1990-id2042-id1972-id1905"
          },
          {
            "id": "id2046-id2047-id2048",
            "name": "id2046-id2047-id2048"
          }
        ],
        "first_id": "id1990-id2006-id1998",
        "has_more": true,
        "last_id": "id2046-id2047-id2048"
      },
      "cursorShape": {
        "colonSuffixIsDigits": false,
        "hasColon": false,
        "length": 28,
        "strictNamePattern": true,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "agents",
      "originalItemCount": 20,
      "page": 3,
      "recordedAt": "2026-12-15T14:44:27.377312+00:00",
      "retainedItemCount": 20,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "id": "id2050-id2023-id2051",
            "name": "id2050-id2023-id2051"
          },
          {
            "id": "id2053-id2047-id1912",
            "name": "id2053-id2047-id1912"
          },
          {
            "id": "id2047-id2051-id2055-id2000",
            "name": "id2047-id2051-id2055-id2000"
          },
          {
            "id": "id2057-id2058-id1905-id1911",
            "name": "id2057-id2058-id1905-id1911"
          },
          {
            "id": "id2060-id2061-id2048",
            "name": "id2060-id2061-id2048"
          },
          {
            "id": "id2063",
            "name": "id2063"
          },
          {
            "id": "id2065-id2066-id1905",
            "name": "id2065-id2066-id1905"
          },
          {
            "id": "id2068-id2069-id1905",
            "name": "id2068-id2069-id1905"
          },
          {
            "id": "id2071-id2072-id1905",
            "name": "id2071-id2072-id1905"
          },
          {
            "id": "id2074-id2075-id1905",
            "name": "id2074-id2075-id1905"
          },
          {
            "id": "id2047-id2077-id2048-id1905",
            "name": "id2047-id2077-id2048-id1905"
          },
          {
            "id": "id2079-id2080-id1996-id1905",
            "name": "id2079-id2080-id1996-id1905"
          },
          {
            "id": "id2047-id2082-id2033-id1905",
            "name": "id2047-id2082-id2033-id1905"
          },
          {
            "id": "id2057-id2084-id1905",
            "name": "id2057-id2084-id1905"
          },
          {
            "id": "id2086-id2087-id1996",
            "name": "id2086-id2087-id1996"
          },
          {
            "id": "id2089-id2090",
            "name": "id2089-id2090"
          },
          {
            "id": "id2057-id2048",
            "name": "id2057-id2048"
          },
          {
            "id": "id2093-id1981-id2086",
            "name": "id2093-id1981-id2086"
          },
          {
            "id": "id2079-id2095-id2048",
            "name": "id2079-id2095-id2048"
          },
          {
            "id": "id2060-id1962-id2097",
            "name": "id2060-id1962-id2097"
          }
        ],
        "first_id": "id2050-id2023-id2051",
        "has_more": true,
        "last_id": "id2060-id1962-id2097"
      },
      "cursorShape": {
        "colonSuffixIsDigits": false,
        "hasColon": false,
        "length": 22,
        "strictNamePattern": true,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "agents",
      "originalItemCount": 20,
      "page": 4,
      "recordedAt": "2026-12-15T14:44:27.585636+00:00",
      "retainedItemCount": 20,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "id": "id2060-id1962-id2099",
            "name": "id2060-id1962-id2099"
          },
          {
            "id": "id2060-id1962-id2101",
            "name": "id2060-id1962-id2101"
          },
          {
            "id": "id2032-id2103",
            "name": "id2032-id2103"
          },
          {
            "id": "id2105-id2106-id1905",
            "name": "id2105-id2106-id1905"
          },
          {
            "id": "id1981-id2048-id2108",
            "name": "id1981-id2048-id2108"
          },
          {
            "id": "id1981-id1982-id2110",
            "name": "id1981-id1982-id2110"
          },
          {
            "id": "id2065-id2112-id2113",
            "name": "id2065-id2112-id2113"
          },
          {
            "id": "id1979-id2115-id2113-id2116",
            "name": "id1979-id2115-id2113-id2116"
          },
          {
            "id": "id2089-id2118-id2011-id1905",
            "name": "id2089-id2118-id2011-id1905"
          },
          {
            "id": "id2120",
            "name": "id2120"
          },
          {
            "id": "id2122",
            "name": "id2122"
          },
          {
            "id": "id2124",
            "name": "id2124"
          },
          {
            "id": "id2126-id2127-id2128-id2129-id1905",
            "name": "id2126-id2127-id2128-id2129-id1905"
          },
          {
            "id": "id2131",
            "name": "id2131"
          },
          {
            "id": "id2133",
            "name": "id2133"
          },
          {
            "id": "id2135-id2136-id2137-id1905",
            "name": "id2135-id2136-id2137-id1905"
          },
          {
            "id": "id2135-id2139-id2140-id1905",
            "name": "id2135-id2139-id2140-id1905"
          },
          {
            "id": "id2142-id2143-id2048",
            "name": "id2142-id2143-id2048"
          },
          {
            "id": "id2143-id2048-id2145-id2146",
            "name": "id2143-id2048-id2145-id2146"
          },
          {
            "id": "id2148",
            "name": "id2148"
          }
        ],
        "first_id": "id2060-id1962-id2099",
        "has_more": true,
        "last_id": "id2148"
      },
      "cursorShape": {
        "colonSuffixIsDigits": false,
        "hasColon": false,
        "length": 23,
        "strictNamePattern": true,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "agents",
      "originalItemCount": 20,
      "page": 5,
      "recordedAt": "2026-12-15T14:44:27.811461+00:00",
      "retainedItemCount": 20,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "id": "id2150",
            "name": "id2150"
          },
          {
            "id": "id2152",
            "name": "id2152"
          },
          {
            "id": "id2154",
            "name": "id2154"
          },
          {
            "id": "id2156",
            "name": "id2156"
          },
          {
            "id": "id2158",
            "name": "id2158"
          },
          {
            "id": "id2160",
            "name": "id2160"
          },
          {
            "id": "id2162-id2084-id1905",
            "name": "id2162-id2084-id1905"
          },
          {
            "id": "id2164-id2165-id2162-id2048",
            "name": "id2164-id2165-id2162-id2048"
          },
          {
            "id": "id1937-id1905",
            "name": "id1937-id1905"
          },
          {
            "id": "id2168-id2169-id1905",
            "name": "id2168-id2169-id1905"
          },
          {
            "id": "id2171-id2172-id1905",
            "name": "id2171-id2172-id1905"
          },
          {
            "id": "id2174-id2129-id2175",
            "name": "id2174-id2129-id2175"
          },
          {
            "id": "id2177-id2113",
            "name": "id2177-id2113"
          },
          {
            "id": "id2179-id2180",
            "name": "id2179-id2180"
          },
          {
            "id": "id2182-id2183",
            "name": "id2182-id2183"
          },
          {
            "id": "id2182-id2185",
            "name": "id2182-id2185"
          },
          {
            "id": "id2182-id2187",
            "name": "id2182-id2187"
          },
          {
            "id": "id2189-id2190-id2113",
            "name": "id2189-id2190-id2113"
          },
          {
            "id": "id2192-id2084",
            "name": "id2192-id2084"
          }
        ],
        "first_id": "id2150",
        "has_more": false,
        "last_id": "id2192-id2084"
      },
      "cursorShape": {
        "colonSuffixIsDigits": false,
        "hasColon": false,
        "length": 14,
        "strictNamePattern": true,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "agents",
      "originalItemCount": 19,
      "page": 6,
      "recordedAt": "2026-12-15T14:44:27.983777+00:00",
      "retainedItemCount": 19,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1903-id1904-id1905-id1906:1",
            "instance_identity": {
              "principal_id": "id2197-id2198-id2199-id2200-id2201"
            },
            "name": "id1902-id1903-id1904-id1905-id1906",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1904-id1905-id1906:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1904-id1905-id1906:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 30,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1904-id1905-id1906",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.086923+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2214.id2218"
              }
            },
            "id": "id1902-id1903-id1908-id1909:1",
            "instance_identity": {
              "principal_id": "id1535-id1536-id1537-id1538-id1539"
            },
            "name": "id1902-id1903-id1908-id1909",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1908-id1909:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1908-id1909:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1908-id1909",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.194866+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1903-id1911-id1912:1",
            "instance_identity": {
              "principal_id": "id2220-id2221-id2222-id2223-id2224"
            },
            "name": "id1902-id1903-id1911-id1912",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1911-id1912:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1911-id1912:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1911-id1912",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.312224+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1903-id1904-id1914-id1915:1",
            "instance_identity": {
              "principal_id": "id2226-id2227-id2228-id2229-id2230"
            },
            "name": "id1902-id1903-id1904-id1914-id1915",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1904-id1914-id1915:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1904-id1914-id1915:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 29,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1904-id1914-id1915",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.411333+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1903-id1904-id1905:1",
            "instance_identity": {
              "principal_id": "id2232-id2233-id2234-id2235-id2236"
            },
            "name": "id1902-id1903-id1904-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1904-id1905:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1904-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1904-id1905",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.512342+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1903-id1918-id1919:1",
            "instance_identity": {
              "principal_id": "id2238-id2239-id2240-id2241-id2242"
            },
            "name": "id1902-id1903-id1918-id1919",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1918-id1919:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1918-id1919:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 21,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1918-id1919",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.615852+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1903-id1918-id1912:1",
            "instance_identity": {
              "principal_id": "id2244-id2245-id2246-id2247-id2248"
            },
            "name": "id1902-id1903-id1918-id1912",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1918-id1912:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1918-id1912:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 21,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1918-id1912",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.720397+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1903-id1922-id1914-id1915:1",
            "instance_identity": {
              "principal_id": "id2250-id2251-id2252-id2253-id2254"
            },
            "name": "id1902-id1903-id1922-id1914-id1915",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1922-id1914-id1915:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1922-id1914-id1915:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 30,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1922-id1914-id1915",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.829392+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1903-id1922-id1905:1",
            "instance_identity": {
              "principal_id": "id2256-id2257-id2258-id2259-id2260"
            },
            "name": "id1902-id1903-id1922-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1903-id1922-id1905:1",
        "has_more": false,
        "last_id": "id1902-id1903-id1922-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1903-id1922-id1905",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:28.947868+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1902-id1925-id1926-id1927:1",
            "instance_identity": {
              "principal_id": "id2262-id2263-id2264-id2265-id2266"
            },
            "name": "id1902-id1925-id1926-id1927",
            "version": "id2195"
          }
        ],
        "first_id": "id1902-id1925-id1926-id1927:1",
        "has_more": false,
        "last_id": "id1902-id1925-id1926-id1927:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1902-id1925-id1926-id1927",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:29.050938+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:2",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2269"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:3",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2272"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:4",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2275"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:5",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2278"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:6",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:7",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:8",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:9",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:10",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:11",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:12",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1929-id1930-id1931:1",
            "instance_identity": {
              "principal_id": "id1505-id1506-id1507-id1508-id1509"
            },
            "name": "id1929-id1930-id1931",
            "version": "id2195"
          }
        ],
        "first_id": "id1929-id1930-id1931:2",
        "has_more": false,
        "last_id": "id1929-id1930-id1931:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1929-id1930-id1931",
      "originalItemCount": 12,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:29.184141+00:00",
      "retainedItemCount": 12,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1933-id1934:1",
            "instance_identity": {
              "principal_id": "id2301-id2302-id2303-id2304-id2305"
            },
            "name": "id1933-id1934",
            "version": "id2195"
          }
        ],
        "first_id": "id1933-id1934:1",
        "has_more": false,
        "last_id": "id1933-id1934:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 14,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1933-id1934",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:29.297655+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1936-id1937:12",
            "instance_identity": {
              "principal_id": "id2307-id2308-id2309-id2310-id2311"
            },
            "name": "id1936-id1937",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1936-id1937:1",
            "instance_identity": {
              "principal_id": "id2307-id2308-id2309-id2310-id2311"
            },
            "name": "id1936-id1937",
            "version": "id2195"
          }
        ],
        "first_id": "id1936-id1937:12",
        "has_more": false,
        "last_id": "id1936-id1937:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 11,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1936-id1937",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:29.411583+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1939-id1940-id1905:6",
            "instance_identity": {
              "principal_id": "id1481-id1482-id1483-id1484-id1485"
            },
            "name": "id1939-id1940-id1905",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1939-id1940-id1905:7",
            "instance_identity": {
              "principal_id": "id1481-id1482-id1483-id1484-id1485"
            },
            "name": "id1939-id1940-id1905",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1939-id1940-id1905:8",
            "instance_identity": {
              "principal_id": "id1481-id1482-id1483-id1484-id1485"
            },
            "name": "id1939-id1940-id1905",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1939-id1940-id1905:9",
            "instance_identity": {
              "principal_id": "id1481-id1482-id1483-id1484-id1485"
            },
            "name": "id1939-id1940-id1905",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1939-id1940-id1905:10",
            "instance_identity": {
              "principal_id": "id1481-id1482-id1483-id1484-id1485"
            },
            "name": "id1939-id1940-id1905",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1939-id1940-id1905:11",
            "instance_identity": {
              "principal_id": "id1481-id1482-id1483-id1484-id1485"
            },
            "name": "id1939-id1940-id1905",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1939-id1940-id1905:12",
            "instance_identity": {
              "principal_id": "id1481-id1482-id1483-id1484-id1485"
            },
            "name": "id1939-id1940-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1939-id1940-id1905:1",
            "instance_identity": {
              "principal_id": "id1481-id1482-id1483-id1484-id1485"
            },
            "name": "id1939-id1940-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1939-id1940-id1905:6",
        "has_more": false,
        "last_id": "id1939-id1940-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1939-id1940-id1905",
      "originalItemCount": 8,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:29.540391+00:00",
      "retainedItemCount": 8,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:5",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2278"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:6",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:7",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:8",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:9",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:10",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:11",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:12",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1905:1",
            "instance_identity": {
              "principal_id": "id1487-id1488-id1489-id1490-id1491"
            },
            "name": "id1942-id1940-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1942-id1940-id1905:5",
        "has_more": false,
        "last_id": "id1942-id1940-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 26,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1942-id1940-id1905",
      "originalItemCount": 9,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:29.649384+00:00",
      "retainedItemCount": 9,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1944-id1905-id1945:1",
            "instance_identity": {
              "principal_id": "id2313-id2314-id2315-id2316-id2317"
            },
            "name": "id1944-id1905-id1945",
            "version": "id2195"
          }
        ],
        "first_id": "id1944-id1905-id1945:1",
        "has_more": false,
        "last_id": "id1944-id1905-id1945:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1944-id1905-id1945",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:29.789708+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1947-id1948:10",
            "instance_identity": {
              "principal_id": "id2319-id2320-id2321-id2322-id2323"
            },
            "name": "id1947-id1948",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1947-id1948:11",
            "instance_identity": {
              "principal_id": "id2319-id2320-id2321-id2322-id2323"
            },
            "name": "id1947-id1948",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1947-id1948:12",
            "instance_identity": {
              "principal_id": "id2319-id2320-id2321-id2322-id2323"
            },
            "name": "id1947-id1948",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1947-id1948:1",
            "instance_identity": {
              "principal_id": "id2319-id2320-id2321-id2322-id2323"
            },
            "name": "id1947-id1948",
            "version": "id2195"
          }
        ],
        "first_id": "id1947-id1948:10",
        "has_more": false,
        "last_id": "id1947-id1948:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 10,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1947-id1948",
      "originalItemCount": 4,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:29.920065+00:00",
      "retainedItemCount": 4,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1947-id1940:6",
            "instance_identity": {
              "principal_id": "id2325-id2326-id2327-id2328-id2329"
            },
            "name": "id1947-id1940",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1947-id1940:7",
            "instance_identity": {
              "principal_id": "id2325-id2326-id2327-id2328-id2329"
            },
            "name": "id1947-id1940",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1947-id1940:8",
            "instance_identity": {
              "principal_id": "id2325-id2326-id2327-id2328-id2329"
            },
            "name": "id1947-id1940",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1947-id1940:9",
            "instance_identity": {
              "principal_id": "id2325-id2326-id2327-id2328-id2329"
            },
            "name": "id1947-id1940",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1947-id1940:10",
            "instance_identity": {
              "principal_id": "id2325-id2326-id2327-id2328-id2329"
            },
            "name": "id1947-id1940",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1947-id1940:11",
            "instance_identity": {
              "principal_id": "id2325-id2326-id2327-id2328-id2329"
            },
            "name": "id1947-id1940",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1947-id1940:12",
            "instance_identity": {
              "principal_id": "id2325-id2326-id2327-id2328-id2329"
            },
            "name": "id1947-id1940",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1947-id1940:1",
            "instance_identity": {
              "principal_id": "id2325-id2326-id2327-id2328-id2329"
            },
            "name": "id1947-id1940",
            "version": "id2195"
          }
        ],
        "first_id": "id1947-id1940:6",
        "has_more": false,
        "last_id": "id1947-id1940:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 15,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1947-id1940",
      "originalItemCount": 8,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:30.071545+00:00",
      "retainedItemCount": 8,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1953-id1948:9",
            "instance_identity": {
              "principal_id": "id2331-id2332-id2333-id2334-id2335"
            },
            "name": "id1951-id1952-id1953-id1948",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1953-id1948:10",
            "instance_identity": {
              "principal_id": "id2331-id2332-id2333-id2334-id2335"
            },
            "name": "id1951-id1952-id1953-id1948",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1953-id1948:11",
            "instance_identity": {
              "principal_id": "id2331-id2332-id2333-id2334-id2335"
            },
            "name": "id1951-id1952-id1953-id1948",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1953-id1948:12",
            "instance_identity": {
              "principal_id": "id2331-id2332-id2333-id2334-id2335"
            },
            "name": "id1951-id1952-id1953-id1948",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1953-id1948:1",
            "instance_identity": {
              "principal_id": "id2331-id2332-id2333-id2334-id2335"
            },
            "name": "id1951-id1952-id1953-id1948",
            "version": "id2195"
          }
        ],
        "first_id": "id1951-id1952-id1953-id1948:9",
        "has_more": false,
        "last_id": "id1951-id1952-id1953-id1948:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 27,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1951-id1952-id1953-id1948",
      "originalItemCount": 5,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:30.403219+00:00",
      "retainedItemCount": 5,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:13",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2338"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:14",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2347"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:15",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2350"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:16",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2353"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:17",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2356"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:18",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2359"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:19",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2362"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:20",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2365"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:21",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2368"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:22",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2371"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:23",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2374"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:24",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2377"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:25",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2380"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:2",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2269"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:3",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2272"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:4",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2275"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:5",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2278"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:6",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:7",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:8",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2287"
          }
        ],
        "first_id": "id1951-id1942-id1905:13",
        "has_more": true,
        "last_id": "id1951-id1942-id1905:8"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1951-id1942-id1905",
      "originalItemCount": 20,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:30.541417+00:00",
      "retainedItemCount": 20,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:9",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:10",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:11",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:12",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1905:1",
            "instance_identity": {
              "principal_id": "id2340-id2341-id2342-id2343-id2344"
            },
            "name": "id1951-id1942-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1951-id1942-id1905:9",
        "has_more": false,
        "last_id": "id1951-id1942-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1951-id1942-id1905",
      "originalItemCount": 5,
      "page": 2,
      "recordedAt": "2026-12-15T14:44:30.677984+00:00",
      "retainedItemCount": 5,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1940:9",
            "instance_identity": {
              "principal_id": "id2382-id2383-id2384-id2385-id2386"
            },
            "name": "id1951-id1952-id1940",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1940:10",
            "instance_identity": {
              "principal_id": "id2382-id2383-id2384-id2385-id2386"
            },
            "name": "id1951-id1952-id1940",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1940:11",
            "instance_identity": {
              "principal_id": "id2382-id2383-id2384-id2385-id2386"
            },
            "name": "id1951-id1952-id1940",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1940:12",
            "instance_identity": {
              "principal_id": "id2382-id2383-id2384-id2385-id2386"
            },
            "name": "id1951-id1952-id1940",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1951-id1952-id1940:1",
            "instance_identity": {
              "principal_id": "id2382-id2383-id2384-id2385-id2386"
            },
            "name": "id1951-id1952-id1940",
            "version": "id2195"
          }
        ],
        "first_id": "id1951-id1952-id1940:9",
        "has_more": false,
        "last_id": "id1951-id1952-id1940:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1951-id1952-id1940",
      "originalItemCount": 5,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:30.781050+00:00",
      "retainedItemCount": 5,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1957-id1905:1",
            "instance_identity": {
              "principal_id": "id2388-id2389-id2390-id2391-id2392"
            },
            "name": "id1957-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1957-id1905:1",
        "has_more": false,
        "last_id": "id1957-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 12,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1957-id1905",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:30.890998+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1951-id1942-id1959:1",
            "instance_identity": {
              "principal_id": "id2394-id2395-id2396-id2397-id2398"
            },
            "name": "id1951-id1942-id1959",
            "version": "id2195"
          }
        ],
        "first_id": "id1951-id1942-id1959:1",
        "has_more": false,
        "last_id": "id1951-id1942-id1959:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1951-id1942-id1959",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:30.996164+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1961-id1962-id1905:1",
            "instance_identity": {
              "principal_id": "id2400-id2401-id2402-id2403-id2404"
            },
            "name": "id1961-id1962-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1961-id1962-id1905:1",
        "has_more": false,
        "last_id": "id1961-id1962-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1961-id1962-id1905",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:31.111144+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1939-id1964-id1965-id1966:1",
            "instance_identity": {
              "principal_id": "id2406-id2407-id2408-id2409-id2410"
            },
            "name": "id1939-id1964-id1965-id1966",
            "version": "id2195"
          }
        ],
        "first_id": "id1939-id1964-id1965-id1966:1",
        "has_more": false,
        "last_id": "id1939-id1964-id1965-id1966:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1939-id1964-id1965-id1966",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:31.271025+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1942-id1964-id1965-id1966:1",
            "instance_identity": {
              "principal_id": "id2412-id2413-id2414-id2415-id2416"
            },
            "name": "id1942-id1964-id1965-id1966",
            "version": "id2195"
          }
        ],
        "first_id": "id1942-id1964-id1965-id1966:1",
        "has_more": false,
        "last_id": "id1942-id1964-id1965-id1966:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1942-id1964-id1965-id1966",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:31.399871+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423-id2424"
              }
            },
            "id": "id1942-id1940-id1969:26",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2419"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1969:27",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2427"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423-id2424"
              }
            },
            "id": "id1942-id1940-id1969:28",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2430"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423-id2424"
              }
            },
            "id": "id1942-id1940-id1969:29",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2433"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2438-id2439-id2440-id2441"
              }
            },
            "id": "id1942-id1940-id1969:30",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2436"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2438-id2439-id2446-id2447"
              }
            },
            "id": "id1942-id1940-id1969:31",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2444"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423-id2424"
              }
            },
            "id": "id1942-id1940-id1969:32",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2450"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2455-id2456-id2457"
              }
            },
            "id": "id1942-id1940-id1969:33",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2453"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2455-id2462-id2463"
              }
            },
            "id": "id1942-id1940-id1969:34",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2460"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2455-id2446-id2447-id2468"
              }
            },
            "id": "id1942-id1940-id1969:35",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2466"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2455-id2462-id2473"
              }
            },
            "id": "id1942-id1940-id1969:36",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2471"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423"
              }
            },
            "id": "id1942-id1940-id1969:37",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2476"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2482-id2483-id2484"
              }
            },
            "id": "id1942-id1940-id1969:38",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2480"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2482-id2483-id2446-id2489"
              }
            },
            "id": "id1942-id1940-id1969:39",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2487"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2482-id2483-id2446-id2494"
              }
            },
            "id": "id1942-id1940-id1969:40",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2492"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2482-id2483-id2468"
              }
            },
            "id": "id1942-id1940-id1969:41",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2497"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423"
              }
            },
            "id": "id1942-id1940-id1969:42",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2501"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2507-id2508-id2509-id2441"
              }
            },
            "id": "id1942-id1940-id1969:43",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2504"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2514-id2508-id2509"
              }
            },
            "id": "id1942-id1940-id1969:44",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2512"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2519-id2520-id2521-id2508-id2447"
              }
            },
            "id": "id1942-id1940-id1969:45",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2517"
          }
        ],
        "first_id": "id1942-id1940-id1969:26",
        "has_more": true,
        "last_id": "id1942-id1940-id1969:45"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 27,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1942-id1940-id1969",
      "originalItemCount": 20,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:31.537202+00:00",
      "retainedItemCount": 20,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2526-id2520-id2521-id2508-id2509"
              }
            },
            "id": "id1942-id1940-id1969:46",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2524"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2531-id2508-id2447-id2468"
              }
            },
            "id": "id1942-id1940-id1969:47",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2529"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2463-id2508-id2509-id2468"
              }
            },
            "id": "id1942-id1940-id1969:48",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2534"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2473-id2540"
              }
            },
            "id": "id1942-id1940-id1969:49",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2538"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2542"
              }
            },
            "id": "id1942-id1940-id1969:13",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2338"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2544"
              }
            },
            "id": "id1942-id1940-id1969:14",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2347"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2440-id2441"
              }
            },
            "id": "id1942-id1940-id1969:15",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2350"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2547-id2548"
              }
            },
            "id": "id1942-id1940-id1969:16",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2353"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2550"
              }
            },
            "id": "id1942-id1940-id1969:17",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2356"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2508"
              }
            },
            "id": "id1942-id1940-id1969:18",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2359"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2446-id2439-id2457"
              }
            },
            "id": "id1942-id1940-id1969:19",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2362"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2484"
              }
            },
            "id": "id1942-id1940-id1969:20",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2365"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2439-id2555"
              }
            },
            "id": "id1942-id1940-id1969:21",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2368"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2506-id2540"
              }
            },
            "id": "id1942-id1940-id1969:22",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2371"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2558"
              }
            },
            "id": "id1942-id1940-id1969:23",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2374"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2560"
              }
            },
            "id": "id1942-id1940-id1969:24",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2377"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423"
              }
            },
            "id": "id1942-id1940-id1969:25",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2380"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2558"
              }
            },
            "id": "id1942-id1940-id1969:2",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2269"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1969:3",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2272"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2562"
              }
            },
            "id": "id1942-id1940-id1969:4",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2275"
          }
        ],
        "first_id": "id1942-id1940-id1969:46",
        "has_more": true,
        "last_id": "id1942-id1940-id1969:4"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 27,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1942-id1940-id1969",
      "originalItemCount": 20,
      "page": 2,
      "recordedAt": "2026-12-15T14:44:31.686220+00:00",
      "retainedItemCount": 20,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423"
              }
            },
            "id": "id1942-id1940-id1969:5",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2278"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2558"
              }
            },
            "id": "id1942-id1940-id1969:6",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423"
              }
            },
            "id": "id1942-id1940-id1969:7",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1969:8",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2562"
              }
            },
            "id": "id1942-id1940-id1969:9",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423"
              }
            },
            "id": "id1942-id1940-id1969:10",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1969:11",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1969:12",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940-id1969:1",
            "instance_identity": {
              "principal_id": "id1463-id1464-id1465-id1466-id1467"
            },
            "name": "id1942-id1940-id1969",
            "version": "id2195"
          }
        ],
        "first_id": "id1942-id1940-id1969:5",
        "has_more": false,
        "last_id": "id1942-id1940-id1969:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 26,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1942-id1940-id1969",
      "originalItemCount": 9,
      "page": 3,
      "recordedAt": "2026-12-15T14:44:31.808998+00:00",
      "retainedItemCount": 9,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2564-id2423-id2424"
              }
            },
            "id": "id1942-id1940:40",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2492"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2564-id2423-id2424"
              }
            },
            "id": "id1942-id1940:41",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2497"
          },
          {
            "definition": {
              "kind": "hosted",
              "rai_config": {
                "rai_policy_name": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2564-id2423-id2424"
              }
            },
            "id": "id1942-id1940:42",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2501"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:43",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2504"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:44",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2512"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:45",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2517"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:46",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2524"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:47",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2529"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:48",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2534"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:49",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2538"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:13",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2338"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:14",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2347"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:15",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2350"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:16",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2353"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:17",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2356"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:18",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2359"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:19",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2362"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:20",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2365"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:21",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2368"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:22",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2371"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:23",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2374"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:24",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2377"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:25",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2380"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:2",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2269"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:3",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2272"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:4",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2275"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:5",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2278"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:6",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:7",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:8",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:9",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2290"
          }
        ],
        "first_id": "id1942-id1940:40",
        "has_more": true,
        "last_id": "id1942-id1940:9"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1942-id1940",
      "originalItemCount": 31,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:31.950529+00:00",
      "retainedItemCount": 31,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:10",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:11",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:12",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1942-id1940:1",
            "instance_identity": {
              "principal_id": "id1451-id1452-id1453-id1454-id1455"
            },
            "name": "id1942-id1940",
            "version": "id2195"
          }
        ],
        "first_id": "id1942-id1940:10",
        "has_more": false,
        "last_id": "id1942-id1940:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1942-id1940",
      "originalItemCount": 4,
      "page": 2,
      "recordedAt": "2026-12-15T14:44:32.070221+00:00",
      "retainedItemCount": 4,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1942-id1940-id1972:10",
            "instance_identity": {
              "principal_id": "id2566-id2567-id2568-id2569-id2570"
            },
            "name": "id1942-id1940-id1972",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1942-id1940-id1972:11",
            "instance_identity": {
              "principal_id": "id2566-id2567-id2568-id2569-id2570"
            },
            "name": "id1942-id1940-id1972",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1942-id1940-id1972:12",
            "instance_identity": {
              "principal_id": "id2566-id2567-id2568-id2569-id2570"
            },
            "name": "id1942-id1940-id1972",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1942-id1940-id1972:1",
            "instance_identity": {
              "principal_id": "id2566-id2567-id2568-id2569-id2570"
            },
            "name": "id1942-id1940-id1972",
            "version": "id2195"
          }
        ],
        "first_id": "id1942-id1940-id1972:10",
        "has_more": false,
        "last_id": "id1942-id1940-id1972:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 27,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1942-id1940-id1972",
      "originalItemCount": 4,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:32.187733+00:00",
      "retainedItemCount": 4,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1974-id1975-id1976-id1977:1",
            "instance_identity": {
              "principal_id": "id2572-id2573-id2574-id2575-id2576"
            },
            "name": "id1974-id1975-id1976-id1977",
            "version": "id2195"
          }
        ],
        "first_id": "id1974-id1975-id1976-id1977:1",
        "has_more": false,
        "last_id": "id1974-id1975-id1976-id1977:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 29,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1974-id1975-id1976-id1977",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:32.291431+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id1980-id1981-id1982:11",
            "instance_identity": {
              "principal_id": "id2578-id2579-id2580-id2581-id2582"
            },
            "name": "id1979-id1980-id1981-id1982",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id1980-id1981-id1982:12",
            "instance_identity": {
              "principal_id": "id2578-id2579-id2580-id2581-id2582"
            },
            "name": "id1979-id1980-id1981-id1982",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id1980-id1981-id1982:1",
            "instance_identity": {
              "principal_id": "id2578-id2579-id2580-id2581-id2582"
            },
            "name": "id1979-id1980-id1981-id1982",
            "version": "id2195"
          }
        ],
        "first_id": "id1979-id1980-id1981-id1982:11",
        "has_more": false,
        "last_id": "id1979-id1980-id1981-id1982:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1979-id1980-id1981-id1982",
      "originalItemCount": 3,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:32.428774+00:00",
      "retainedItemCount": 3,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1914-id1984-id1985:12",
            "instance_identity": {
              "principal_id": "id2584-id2585-id2586-id2587-id2588"
            },
            "name": "id1914-id1984-id1985",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1914-id1984-id1985:1",
            "instance_identity": {
              "principal_id": "id2584-id2585-id2586-id2587-id2588"
            },
            "name": "id1914-id1984-id1985",
            "version": "id2195"
          }
        ],
        "first_id": "id1914-id1984-id1985:12",
        "has_more": false,
        "last_id": "id1914-id1984-id1985:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 13,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1914-id1984-id1985",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:32.610220+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1987-id1905-id1988:1",
            "instance_identity": {
              "principal_id": "id2590-id2591-id2592-id2593-id2594"
            },
            "name": "id1987-id1905-id1988",
            "version": "id2195"
          }
        ],
        "first_id": "id1987-id1905-id1988:1",
        "has_more": false,
        "last_id": "id1987-id1905-id1988:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1987-id1905-id1988",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:32.836627+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id1991-id1992-id1993:1",
            "instance_identity": {
              "principal_id": "id2596-id2597-id2598-id2599-id2600"
            },
            "name": "id1990-id1991-id1992-id1993",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id1991-id1992-id1993:1",
        "has_more": false,
        "last_id": "id1990-id1991-id1992-id1993:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id1991-id1992-id1993",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:32.941215+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id1995-id1996:1",
            "instance_identity": {
              "principal_id": "id2602-id2603-id2604-id2605-id2606"
            },
            "name": "id1990-id1995-id1996",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id1995-id1996:1",
        "has_more": false,
        "last_id": "id1990-id1995-id1996:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id1995-id1996",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:33.056082+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id1995-id1998:1",
            "instance_identity": {
              "principal_id": "id2608-id2609-id2610-id2611-id2612"
            },
            "name": "id1990-id1995-id1998",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id1995-id1998:1",
        "has_more": false,
        "last_id": "id1990-id1995-id1998:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 16,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id1995-id1998",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:33.175699+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id1995-id2000:1",
            "instance_identity": {
              "principal_id": "id2614-id2615-id2616-id2617-id2618"
            },
            "name": "id1990-id1995-id2000",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id1995-id2000:1",
        "has_more": false,
        "last_id": "id1990-id1995-id2000:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 16,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id1995-id2000",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:33.277288+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id1995-id1993-id2002:1",
            "instance_identity": {
              "principal_id": "id2620-id2621-id2622-id2623-id2624"
            },
            "name": "id1990-id1995-id1993-id2002",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id1995-id1993-id2002:1",
        "has_more": false,
        "last_id": "id1990-id1995-id1993-id2002:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id1995-id1993-id2002",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:33.400729+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2004-id1992-id1993:11",
            "instance_identity": {
              "principal_id": "id2626-id2627-id2628-id2629-id2630"
            },
            "name": "id1990-id2004-id1992-id1993",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2004-id1992-id1993:12",
            "instance_identity": {
              "principal_id": "id2626-id2627-id2628-id2629-id2630"
            },
            "name": "id1990-id2004-id1992-id1993",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2004-id1992-id1993:1",
            "instance_identity": {
              "principal_id": "id2626-id2627-id2628-id2629-id2630"
            },
            "name": "id1990-id2004-id1992-id1993",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2004-id1992-id1993:11",
        "has_more": false,
        "last_id": "id1990-id2004-id1992-id1993:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 26,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2004-id1992-id1993",
      "originalItemCount": 3,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:33.504830+00:00",
      "retainedItemCount": 3,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2006-id1996:12",
            "instance_identity": {
              "principal_id": "id2632-id2633-id2634-id2635-id2636"
            },
            "name": "id1990-id2006-id1996",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2006-id1996:1",
            "instance_identity": {
              "principal_id": "id2632-id2633-id2634-id2635-id2636"
            },
            "name": "id1990-id2006-id1996",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2006-id1996:12",
        "has_more": false,
        "last_id": "id1990-id2006-id1996:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2006-id1996",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:33.609474+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2006-id1998:12",
            "instance_identity": {
              "principal_id": "id2638-id2639-id2640-id2641-id2642"
            },
            "name": "id1990-id2006-id1998",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2006-id1998:1",
            "instance_identity": {
              "principal_id": "id2638-id2639-id2640-id2641-id2642"
            },
            "name": "id1990-id2006-id1998",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2006-id1998:12",
        "has_more": false,
        "last_id": "id1990-id2006-id1998:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 17,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2006-id1998",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:33.719823+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2006-id2000:12",
            "instance_identity": {
              "principal_id": "id2644-id2645-id2646-id2647-id2648"
            },
            "name": "id1990-id2006-id2000",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2006-id2000:1",
            "instance_identity": {
              "principal_id": "id2644-id2645-id2646-id2647-id2648"
            },
            "name": "id1990-id2006-id2000",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2006-id2000:12",
        "has_more": false,
        "last_id": "id1990-id2006-id2000:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 17,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2006-id2000",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:33.840910+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2006-id1993-id2002:12",
            "instance_identity": {
              "principal_id": "id2650-id2651-id2652-id2653-id2654"
            },
            "name": "id1990-id2006-id1993-id2002",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2006-id1993-id2002:1",
            "instance_identity": {
              "principal_id": "id2650-id2651-id2652-id2653-id2654"
            },
            "name": "id1990-id2006-id1993-id2002",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2006-id1993-id2002:12",
        "has_more": false,
        "last_id": "id1990-id2006-id1993-id2002:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2006-id1993-id2002",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:34.016579+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1990-id2011-id1905-id1926:11",
            "instance_identity": {
              "principal_id": "id1433-id1434-id1435-id1436-id1437"
            },
            "name": "id1990-id2011-id1905-id1926",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1990-id2011-id1905-id1926:12",
            "instance_identity": {
              "principal_id": "id1433-id1434-id1435-id1436-id1437"
            },
            "name": "id1990-id2011-id1905-id1926",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1990-id2011-id1905-id1926:1",
            "instance_identity": {
              "principal_id": "id1433-id1434-id1435-id1436-id1437"
            },
            "name": "id1990-id2011-id1905-id1926",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2011-id1905-id1926:11",
        "has_more": false,
        "last_id": "id1990-id2011-id1905-id1926:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2011-id1905-id1926",
      "originalItemCount": 3,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:34.177359+00:00",
      "retainedItemCount": 3,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1990-id2011-id2002:12",
            "instance_identity": {
              "principal_id": "id1427-id1428-id1429-id1430-id1431"
            },
            "name": "id1990-id2011-id2002",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1990-id2011-id2002:1",
            "instance_identity": {
              "principal_id": "id1427-id1428-id1429-id1430-id1431"
            },
            "name": "id1990-id2011-id2002",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2011-id2002:12",
        "has_more": false,
        "last_id": "id1990-id2011-id2002:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2011-id2002",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:34.301022+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id1993-id2014:12",
            "instance_identity": {
              "principal_id": "id2656-id2657-id2658-id2659-id2660"
            },
            "name": "id1990-id1993-id2014",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id1993-id2014:1",
            "instance_identity": {
              "principal_id": "id2656-id2657-id2658-id2659-id2660"
            },
            "name": "id1990-id1993-id2014",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id1993-id2014:12",
        "has_more": false,
        "last_id": "id1990-id1993-id2014:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 18,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id1993-id2014",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:34.422917+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2016-id2017-id2018:1",
            "instance_identity": {
              "principal_id": "id2662-id2663-id2664-id2665-id2666"
            },
            "name": "id1990-id2016-id2017-id2018",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2016-id2017-id2018:1",
        "has_more": false,
        "last_id": "id1990-id2016-id2017-id2018:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2016-id2017-id2018",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:34.533550+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id1998-id2020:1",
            "instance_identity": {
              "principal_id": "id2668-id2669-id2670-id2671-id2672"
            },
            "name": "id1990-id1998-id2020",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id1998-id2020:1",
        "has_more": false,
        "last_id": "id1990-id1998-id2020:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 16,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id1998-id2020",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:34.638011+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2002-id2000:1",
            "instance_identity": {
              "principal_id": "id2674-id2675-id2676-id2677-id2678"
            },
            "name": "id1990-id2002-id2000",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2002-id2000:1",
        "has_more": false,
        "last_id": "id1990-id2002-id2000:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2002-id2000",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:34.759825+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2023-id2024:1",
            "instance_identity": {
              "principal_id": "id2680-id2681-id2682-id2683-id2684"
            },
            "name": "id1927-id2023-id2024",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2023-id2024:1",
        "has_more": false,
        "last_id": "id1927-id2023-id2024:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2023-id2024",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:34.878047+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2023-id2026:1",
            "instance_identity": {
              "principal_id": "id2686-id2687-id2688-id2689-id2690"
            },
            "name": "id1927-id2023-id2026",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2023-id2026:1",
        "has_more": false,
        "last_id": "id1927-id2023-id2026:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2023-id2026",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:35.059377+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2023-id2028:1",
            "instance_identity": {
              "principal_id": "id2692-id2693-id2694-id2695-id2696"
            },
            "name": "id1927-id2023-id2028",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2023-id2028:1",
        "has_more": false,
        "last_id": "id1927-id2023-id2028:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 16,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2023-id2028",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:35.267222+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2030-id2023-id1922:1",
            "instance_identity": {
              "principal_id": "id2698-id2699-id2700-id2701-id2702"
            },
            "name": "id1927-id2030-id2023-id1922",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2030-id2023-id1922:1",
        "has_more": false,
        "last_id": "id1927-id2030-id2023-id1922:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2030-id2023-id1922",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:35.573256+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2030-id2032-id2033:1",
            "instance_identity": {
              "principal_id": "id2704-id2705-id2706-id2707-id2708"
            },
            "name": "id1927-id2030-id2032-id2033",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2030-id2032-id2033:1",
        "has_more": false,
        "last_id": "id1927-id2030-id2032-id2033:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2030-id2032-id2033",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:35.688572+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2030-id2020-id2035:1",
            "instance_identity": {
              "principal_id": "id2710-id2711-id2712-id2713-id2714"
            },
            "name": "id1927-id2030-id2020-id2035",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2030-id2020-id2035:1",
        "has_more": false,
        "last_id": "id1927-id2030-id2020-id2035:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 29,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2030-id2020-id2035",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:35.816573+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2030-id2037:1",
            "instance_identity": {
              "principal_id": "id2716-id2717-id2718-id2719-id2720"
            },
            "name": "id1927-id2030-id2037",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2030-id2037:1",
        "has_more": false,
        "last_id": "id1927-id2030-id2037:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 21,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2030-id2037",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:35.928463+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2039-id1914-id2040:1",
            "instance_identity": {
              "principal_id": "id2722-id2723-id2724-id2725-id2726"
            },
            "name": "id1927-id2039-id1914-id2040",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2039-id1914-id2040:1",
        "has_more": false,
        "last_id": "id1927-id2039-id1914-id2040:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 21,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2039-id1914-id2040",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.053475+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1927-id2039-id2042-id1906-id2043:1",
            "instance_identity": {
              "principal_id": "id2728-id2729-id2730-id2731-id2732"
            },
            "name": "id1927-id2039-id2042-id1906-id2043",
            "version": "id2195"
          }
        ],
        "first_id": "id1927-id2039-id2042-id1906-id2043:1",
        "has_more": false,
        "last_id": "id1927-id2039-id2042-id1906-id2043:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 30,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1927-id2039-id2042-id1906-id2043",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.165942+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1990-id2042-id1972-id1905:1",
            "instance_identity": {
              "principal_id": "id2734-id2735-id2664-id2736-id2737"
            },
            "name": "id1990-id2042-id1972-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1990-id2042-id1972-id1905:1",
        "has_more": false,
        "last_id": "id1990-id2042-id1972-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1990-id2042-id1972-id1905",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.287197+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2046-id2047-id2048:12",
            "instance_identity": {
              "principal_id": "id2739-id2740-id2741-id2742-id2743"
            },
            "name": "id2046-id2047-id2048",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2046-id2047-id2048:1",
            "instance_identity": {
              "principal_id": "id2739-id2740-id2741-id2742-id2743"
            },
            "name": "id2046-id2047-id2048",
            "version": "id2195"
          }
        ],
        "first_id": "id2046-id2047-id2048:12",
        "has_more": false,
        "last_id": "id2046-id2047-id2048:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 30,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2046-id2047-id2048",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.425347+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2050-id2023-id2051:23",
            "name": "id2050-id2023-id2051",
            "version": "id2374"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2050-id2023-id2051:24",
            "name": "id2050-id2023-id2051",
            "version": "id2377"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2050-id2023-id2051:10",
            "name": "id2050-id2023-id2051",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2050-id2023-id2051:11",
            "name": "id2050-id2023-id2051",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2050-id2023-id2051:12",
            "name": "id2050-id2023-id2051",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2050-id2023-id2051:1",
            "name": "id2050-id2023-id2051",
            "version": "id2195"
          }
        ],
        "first_id": "id2050-id2023-id2051:23",
        "has_more": false,
        "last_id": "id2050-id2023-id2051:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2050-id2023-id2051",
      "originalItemCount": 6,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.525842+00:00",
      "retainedItemCount": 6,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2053-id2047-id1912:12",
            "instance_identity": {
              "principal_id": "id2745-id2746-id2747-id2748-id2749"
            },
            "name": "id2053-id2047-id1912",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2053-id2047-id1912:1",
            "instance_identity": {
              "principal_id": "id2745-id2746-id2747-id2748-id2749"
            },
            "name": "id2053-id2047-id1912",
            "version": "id2195"
          }
        ],
        "first_id": "id2053-id2047-id1912:12",
        "has_more": false,
        "last_id": "id2053-id2047-id1912:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2053-id2047-id1912",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.650265+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2051-id2055-id2000:11",
            "name": "id2047-id2051-id2055-id2000",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2051-id2055-id2000:12",
            "name": "id2047-id2051-id2055-id2000",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2051-id2055-id2000:1",
            "name": "id2047-id2051-id2055-id2000",
            "version": "id2195"
          }
        ],
        "first_id": "id2047-id2051-id2055-id2000:11",
        "has_more": false,
        "last_id": "id2047-id2051-id2055-id2000:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 30,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2047-id2051-id2055-id2000",
      "originalItemCount": 3,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.768799+00:00",
      "retainedItemCount": 3,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2057-id2058-id1905-id1911:12",
            "name": "id2057-id2058-id1905-id1911",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2057-id2058-id1905-id1911:1",
            "name": "id2057-id2058-id1905-id1911",
            "version": "id2195"
          }
        ],
        "first_id": "id2057-id2058-id1905-id1911:12",
        "has_more": false,
        "last_id": "id2057-id2058-id1905-id1911:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 26,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2057-id2058-id1905-id1911",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.882646+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2060-id2061-id2048:12",
            "name": "id2060-id2061-id2048",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2060-id2061-id2048:1",
            "name": "id2060-id2061-id2048",
            "version": "id2195"
          }
        ],
        "first_id": "id2060-id2061-id2048:12",
        "has_more": false,
        "last_id": "id2060-id2061-id2048:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 27,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2060-id2061-id2048",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:36.988619+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2063:9",
            "name": "id2063",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2063:10",
            "name": "id2063",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2063:11",
            "name": "id2063",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2063:12",
            "name": "id2063",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2063:1",
            "name": "id2063",
            "version": "id2195"
          }
        ],
        "first_id": "id2063:9",
        "has_more": false,
        "last_id": "id2063:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2063",
      "originalItemCount": 5,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:37.109821+00:00",
      "retainedItemCount": 5,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2065-id2066-id1905:25",
            "name": "id2065-id2066-id1905",
            "version": "id2380"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2065-id2066-id1905:2",
            "name": "id2065-id2066-id1905",
            "version": "id2269"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2065-id2066-id1905:1",
            "name": "id2065-id2066-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2065-id2066-id1905:25",
        "has_more": false,
        "last_id": "id2065-id2066-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 27,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2065-id2066-id1905",
      "originalItemCount": 3,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:37.324217+00:00",
      "retainedItemCount": 3,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2068-id2069-id1905:12",
            "instance_identity": {
              "principal_id": "id2751-id2752-id2753-id2754-id2755"
            },
            "name": "id2068-id2069-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2068-id2069-id1905:1",
            "instance_identity": {
              "principal_id": "id2751-id2752-id2753-id2754-id2755"
            },
            "name": "id2068-id2069-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2068-id2069-id1905:12",
        "has_more": false,
        "last_id": "id2068-id2069-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2068-id2069-id1905",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:37.441029+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2071-id2072-id1905:12",
            "instance_identity": {
              "principal_id": "id2757-id2758-id2759-id2760-id2761"
            },
            "name": "id2071-id2072-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2071-id2072-id1905:1",
            "instance_identity": {
              "principal_id": "id2757-id2758-id2759-id2760-id2761"
            },
            "name": "id2071-id2072-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2071-id2072-id1905:12",
        "has_more": false,
        "last_id": "id2071-id2072-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 29,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2071-id2072-id1905",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:37.556400+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2074-id2075-id1905:12",
            "instance_identity": {
              "principal_id": "id2763-id2764-id2765-id2766-id2767"
            },
            "name": "id2074-id2075-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2074-id2075-id1905:1",
            "instance_identity": {
              "principal_id": "id2763-id2764-id2765-id2766-id2767"
            },
            "name": "id2074-id2075-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2074-id2075-id1905:12",
        "has_more": false,
        "last_id": "id2074-id2075-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2074-id2075-id1905",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:37.678968+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:18",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2359"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:19",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2362"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:7",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:8",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:9",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:10",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:11",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:12",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2077-id2048-id1905:1",
            "name": "id2047-id2077-id2048-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2047-id2077-id2048-id1905:18",
        "has_more": false,
        "last_id": "id2047-id2077-id2048-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 31,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2047-id2077-id2048-id1905",
      "originalItemCount": 9,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:37.769707+00:00",
      "retainedItemCount": 9,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2079-id2080-id1996-id1905:12",
            "instance_identity": {
              "principal_id": "id2769-id2770-id2771-id2772-id2773"
            },
            "name": "id2079-id2080-id1996-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2079-id2080-id1996-id1905:1",
            "instance_identity": {
              "principal_id": "id2769-id2770-id2771-id2772-id2773"
            },
            "name": "id2079-id2080-id1996-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2079-id2080-id1996-id1905:12",
        "has_more": false,
        "last_id": "id2079-id2080-id1996-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 33,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2079-id2080-id1996-id1905",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:37.894939+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2082-id2033-id1905:19",
            "name": "id2047-id2082-id2033-id1905",
            "version": "id2362"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2082-id2033-id1905:20",
            "name": "id2047-id2082-id2033-id1905",
            "version": "id2365"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2082-id2033-id1905:21",
            "name": "id2047-id2082-id2033-id1905",
            "version": "id2368"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2082-id2033-id1905:22",
            "name": "id2047-id2082-id2033-id1905",
            "version": "id2371"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2082-id2033-id1905:23",
            "name": "id2047-id2082-id2033-id1905",
            "version": "id2374"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2047-id2082-id2033-id1905:1",
            "name": "id2047-id2082-id2033-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2047-id2082-id2033-id1905:19",
        "has_more": false,
        "last_id": "id2047-id2082-id2033-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 31,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2047-id2082-id2033-id1905",
      "originalItemCount": 6,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:38.001499+00:00",
      "retainedItemCount": 6,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2057-id2084-id1905:12",
            "instance_identity": {
              "principal_id": "id2775-id2776-id2777-id2778-id2779"
            },
            "name": "id2057-id2084-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2057-id2084-id1905:1",
            "instance_identity": {
              "principal_id": "id2775-id2776-id2777-id2778-id2779"
            },
            "name": "id2057-id2084-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2057-id2084-id1905:12",
        "has_more": false,
        "last_id": "id2057-id2084-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2057-id2084-id1905",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:38.149287+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2086-id2087-id1996:12",
            "instance_identity": {
              "principal_id": "id2781-id2782-id2783-id2784-id2785"
            },
            "name": "id2086-id2087-id1996",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2086-id2087-id1996:1",
            "instance_identity": {
              "principal_id": "id2781-id2782-id2783-id2784-id2785"
            },
            "name": "id2086-id2087-id1996",
            "version": "id2195"
          }
        ],
        "first_id": "id2086-id2087-id1996:12",
        "has_more": false,
        "last_id": "id2086-id2087-id1996:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2086-id2087-id1996",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:38.357229+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2089-id2090:12",
            "instance_identity": {
              "principal_id": "id2787-id2788-id2789-id2790-id2791"
            },
            "name": "id2089-id2090",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2089-id2090:1",
            "instance_identity": {
              "principal_id": "id2787-id2788-id2789-id2790-id2791"
            },
            "name": "id2089-id2090",
            "version": "id2195"
          }
        ],
        "first_id": "id2089-id2090:12",
        "has_more": false,
        "last_id": "id2089-id2090:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 15,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2089-id2090",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:38.479128+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2057-id2048:12",
            "instance_identity": {
              "principal_id": "id2793-id2794-id2795-id2796-id2797"
            },
            "name": "id2057-id2048",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2057-id2048:1",
            "instance_identity": {
              "principal_id": "id2793-id2794-id2795-id2796-id2797"
            },
            "name": "id2057-id2048",
            "version": "id2195"
          }
        ],
        "first_id": "id2057-id2048:12",
        "has_more": false,
        "last_id": "id2057-id2048:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 14,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2057-id2048",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:38.590238+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2093-id1981-id2086:12",
            "instance_identity": {
              "principal_id": "id2799-id2800-id2801-id2802-id2803"
            },
            "name": "id2093-id1981-id2086",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2093-id1981-id2086:1",
            "instance_identity": {
              "principal_id": "id2799-id2800-id2801-id2802-id2803"
            },
            "name": "id2093-id1981-id2086",
            "version": "id2195"
          }
        ],
        "first_id": "id2093-id1981-id2086:12",
        "has_more": false,
        "last_id": "id2093-id1981-id2086:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 27,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2093-id1981-id2086",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:38.703356+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2079-id2095-id2048:12",
            "name": "id2079-id2095-id2048",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2079-id2095-id2048:1",
            "name": "id2079-id2095-id2048",
            "version": "id2195"
          }
        ],
        "first_id": "id2079-id2095-id2048:12",
        "has_more": false,
        "last_id": "id2079-id2095-id2048:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 28,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2079-id2095-id2048",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:38.854926+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2060-id1962-id2097:12",
            "instance_identity": {
              "principal_id": "id2805-id2806-id2807-id2808-id2809"
            },
            "name": "id2060-id1962-id2097",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2060-id1962-id2097:1",
            "instance_identity": {
              "principal_id": "id2805-id2806-id2807-id2808-id2809"
            },
            "name": "id2060-id1962-id2097",
            "version": "id2195"
          }
        ],
        "first_id": "id2060-id1962-id2097:12",
        "has_more": false,
        "last_id": "id2060-id1962-id2097:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2060-id1962-id2097",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:39.056758+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2060-id1962-id2099:12",
            "instance_identity": {
              "principal_id": "id2811-id2812-id2813-id2814-id2815"
            },
            "name": "id2060-id1962-id2099",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2060-id1962-id2099:1",
            "instance_identity": {
              "principal_id": "id2811-id2812-id2813-id2814-id2815"
            },
            "name": "id2060-id1962-id2099",
            "version": "id2195"
          }
        ],
        "first_id": "id2060-id1962-id2099:12",
        "has_more": false,
        "last_id": "id2060-id1962-id2099:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2060-id1962-id2099",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:39.219756+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2060-id1962-id2101:12",
            "instance_identity": {
              "principal_id": "id2817-id2818-id2819-id2820-id2821"
            },
            "name": "id2060-id1962-id2101",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2060-id1962-id2101:1",
            "instance_identity": {
              "principal_id": "id2817-id2818-id2819-id2820-id2821"
            },
            "name": "id2060-id1962-id2101",
            "version": "id2195"
          }
        ],
        "first_id": "id2060-id1962-id2101:12",
        "has_more": false,
        "last_id": "id2060-id1962-id2101:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2060-id1962-id2101",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:39.358437+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2032-id2103:9",
            "instance_identity": {
              "principal_id": "id2823-id2824-id2825-id2826-id2827"
            },
            "name": "id2032-id2103",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2032-id2103:10",
            "instance_identity": {
              "principal_id": "id2823-id2824-id2825-id2826-id2827"
            },
            "name": "id2032-id2103",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2032-id2103:11",
            "instance_identity": {
              "principal_id": "id2823-id2824-id2825-id2826-id2827"
            },
            "name": "id2032-id2103",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2032-id2103:12",
            "instance_identity": {
              "principal_id": "id2823-id2824-id2825-id2826-id2827"
            },
            "name": "id2032-id2103",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2032-id2103:1",
            "instance_identity": {
              "principal_id": "id2823-id2824-id2825-id2826-id2827"
            },
            "name": "id2032-id2103",
            "version": "id2195"
          }
        ],
        "first_id": "id2032-id2103:9",
        "has_more": false,
        "last_id": "id2032-id2103:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 8,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2032-id2103",
      "originalItemCount": 5,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:39.477311+00:00",
      "retainedItemCount": 5,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:25",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2380"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:2",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2269"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:3",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2272"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:4",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2275"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:5",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2278"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:6",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:7",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:8",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:9",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:10",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:11",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:12",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2105-id2106-id1905:1",
            "instance_identity": {
              "principal_id": "id1421-id1422-id1423-id1424-id1425"
            },
            "name": "id2105-id2106-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2105-id2106-id1905:25",
        "has_more": false,
        "last_id": "id2105-id2106-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 26,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2105-id2106-id1905",
      "originalItemCount": 13,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:39.696333+00:00",
      "retainedItemCount": 13,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1981-id2048-id2108:12",
            "instance_identity": {
              "principal_id": "id1415-id1416-id1417-id1418-id1419"
            },
            "name": "id1981-id2048-id2108",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1981-id2048-id2108:1",
            "instance_identity": {
              "principal_id": "id1415-id1416-id1417-id1418-id1419"
            },
            "name": "id1981-id2048-id2108",
            "version": "id2195"
          }
        ],
        "first_id": "id1981-id2048-id2108:12",
        "has_more": false,
        "last_id": "id1981-id2048-id2108:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 28,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1981-id2048-id2108",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:39.934401+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1981-id1982-id2110:10",
            "instance_identity": {
              "principal_id": "id1409-id1410-id1411-id1412-id1413"
            },
            "name": "id1981-id1982-id2110",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1981-id1982-id2110:11",
            "instance_identity": {
              "principal_id": "id1409-id1410-id1411-id1412-id1413"
            },
            "name": "id1981-id1982-id2110",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1981-id1982-id2110:12",
            "instance_identity": {
              "principal_id": "id1409-id1410-id1411-id1412-id1413"
            },
            "name": "id1981-id1982-id2110",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1981-id1982-id2110:1",
            "instance_identity": {
              "principal_id": "id1409-id1410-id1411-id1412-id1413"
            },
            "name": "id1981-id1982-id2110",
            "version": "id2195"
          }
        ],
        "first_id": "id1981-id1982-id2110:10",
        "has_more": false,
        "last_id": "id1981-id1982-id2110:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 29,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1981-id1982-id2110",
      "originalItemCount": 4,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:40.059219+00:00",
      "retainedItemCount": 4,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:17",
            "name": "id2065-id2112-id2113",
            "version": "id2356"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:4",
            "name": "id2065-id2112-id2113",
            "version": "id2275"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:5",
            "name": "id2065-id2112-id2113",
            "version": "id2278"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:6",
            "name": "id2065-id2112-id2113",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:7",
            "name": "id2065-id2112-id2113",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:8",
            "name": "id2065-id2112-id2113",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:9",
            "name": "id2065-id2112-id2113",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:10",
            "name": "id2065-id2112-id2113",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:11",
            "name": "id2065-id2112-id2113",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:12",
            "name": "id2065-id2112-id2113",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2065-id2112-id2113:1",
            "name": "id2065-id2112-id2113",
            "version": "id2195"
          }
        ],
        "first_id": "id2065-id2112-id2113:17",
        "has_more": false,
        "last_id": "id2065-id2112-id2113:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 28,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2065-id2112-id2113",
      "originalItemCount": 11,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:40.356272+00:00",
      "retainedItemCount": 11,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id2115-id2113-id2116:8",
            "instance_identity": {
              "principal_id": "id1391-id1392-id1393-id1394-id1395"
            },
            "name": "id1979-id2115-id2113-id2116",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id2115-id2113-id2116:9",
            "instance_identity": {
              "principal_id": "id1391-id1392-id1393-id1394-id1395"
            },
            "name": "id1979-id2115-id2113-id2116",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id2115-id2113-id2116:10",
            "instance_identity": {
              "principal_id": "id1391-id1392-id1393-id1394-id1395"
            },
            "name": "id1979-id2115-id2113-id2116",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id2115-id2113-id2116:11",
            "instance_identity": {
              "principal_id": "id1391-id1392-id1393-id1394-id1395"
            },
            "name": "id1979-id2115-id2113-id2116",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id2115-id2113-id2116:12",
            "instance_identity": {
              "principal_id": "id1391-id1392-id1393-id1394-id1395"
            },
            "name": "id1979-id2115-id2113-id2116",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id1979-id2115-id2113-id2116:1",
            "instance_identity": {
              "principal_id": "id1391-id1392-id1393-id1394-id1395"
            },
            "name": "id1979-id2115-id2113-id2116",
            "version": "id2195"
          }
        ],
        "first_id": "id1979-id2115-id2113-id2116:8",
        "has_more": false,
        "last_id": "id1979-id2115-id2113-id2116:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 26,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1979-id2115-id2113-id2116",
      "originalItemCount": 6,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:40.950309+00:00",
      "retainedItemCount": 6,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2089-id2118-id2011-id1905:12",
            "instance_identity": {
              "principal_id": "id1365-id1366-id1367-id1368-id1369"
            },
            "name": "id2089-id2118-id2011-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "hosted"
            },
            "id": "id2089-id2118-id2011-id1905:1",
            "instance_identity": {
              "principal_id": "id1365-id1366-id1367-id1368-id1369"
            },
            "name": "id2089-id2118-id2011-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2089-id2118-id2011-id1905:12",
        "has_more": false,
        "last_id": "id2089-id2118-id2011-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 28,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2089-id2118-id2011-id1905",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:41.366016+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2120:7",
            "name": "id2120",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2120:8",
            "name": "id2120",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2120:9",
            "name": "id2120",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2120:10",
            "name": "id2120",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2120:11",
            "name": "id2120",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2120:12",
            "name": "id2120",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2120:1",
            "name": "id2120",
            "version": "id2195"
          }
        ],
        "first_id": "id2120:7",
        "has_more": false,
        "last_id": "id2120:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 30,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2120",
      "originalItemCount": 7,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:41.740053+00:00",
      "retainedItemCount": 7,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2122:11",
            "name": "id2122",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2122:12",
            "name": "id2122",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2122:1",
            "name": "id2122",
            "version": "id2195"
          }
        ],
        "first_id": "id2122:11",
        "has_more": false,
        "last_id": "id2122:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2122",
      "originalItemCount": 3,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:42.521380+00:00",
      "retainedItemCount": 3,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:25",
            "name": "id2124",
            "version": "id2380"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:2",
            "name": "id2124",
            "version": "id2269"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:3",
            "name": "id2124",
            "version": "id2272"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:4",
            "name": "id2124",
            "version": "id2275"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:5",
            "name": "id2124",
            "version": "id2278"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:6",
            "name": "id2124",
            "version": "id2281"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:7",
            "name": "id2124",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:8",
            "name": "id2124",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:9",
            "name": "id2124",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:10",
            "name": "id2124",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:11",
            "name": "id2124",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:12",
            "name": "id2124",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2124:1",
            "name": "id2124",
            "version": "id2195"
          }
        ],
        "first_id": "id2124:25",
        "has_more": false,
        "last_id": "id2124:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2124",
      "originalItemCount": 13,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:42.905708+00:00",
      "retainedItemCount": 13,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2126-id2127-id2128-id2129-id1905:1",
            "name": "id2126-id2127-id2128-id2129-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2126-id2127-id2128-id2129-id1905:1",
        "has_more": false,
        "last_id": "id2126-id2127-id2128-id2129-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 30,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2126-id2127-id2128-id2129-id1905",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:43.662672+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2131:1",
            "name": "id2131",
            "version": "id2195"
          }
        ],
        "first_id": "id2131:1",
        "has_more": false,
        "last_id": "id2131:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 18,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2131",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:44.117769+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2133:1",
            "name": "id2133",
            "version": "id2195"
          }
        ],
        "first_id": "id2133:1",
        "has_more": false,
        "last_id": "id2133:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2133",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:44.585520+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2135-id2136-id2137-id1905:11",
            "name": "id2135-id2136-id2137-id1905",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2135-id2136-id2137-id1905:12",
            "name": "id2135-id2136-id2137-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2135-id2136-id2137-id1905:1",
            "name": "id2135-id2136-id2137-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2135-id2136-id2137-id1905:11",
        "has_more": false,
        "last_id": "id2135-id2136-id2137-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 21,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2135-id2136-id2137-id1905",
      "originalItemCount": 3,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:44.966695+00:00",
      "retainedItemCount": 3,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2135-id2139-id2140-id1905:1",
            "name": "id2135-id2139-id2140-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2135-id2139-id2140-id1905:1",
        "has_more": false,
        "last_id": "id2135-id2139-id2140-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2135-id2139-id2140-id1905",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:45.113286+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2142-id2143-id2048:1",
            "name": "id2142-id2143-id2048",
            "version": "id2195"
          }
        ],
        "first_id": "id2142-id2143-id2048:1",
        "has_more": false,
        "last_id": "id2142-id2143-id2048:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 34,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2142-id2143-id2048",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:45.242304+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2143-id2048-id2145-id2146:1",
            "name": "id2143-id2048-id2145-id2146",
            "version": "id2195"
          }
        ],
        "first_id": "id2143-id2048-id2145-id2146:1",
        "has_more": false,
        "last_id": "id2143-id2048-id2145-id2146:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 36,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2143-id2048-id2145-id2146",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:45.397268+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2148:1",
            "name": "id2148",
            "version": "id2195"
          }
        ],
        "first_id": "id2148:1",
        "has_more": false,
        "last_id": "id2148:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2148",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:45.515372+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2150:1",
            "name": "id2150",
            "version": "id2195"
          }
        ],
        "first_id": "id2150:1",
        "has_more": false,
        "last_id": "id2150:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2150",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:45.641250+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2152:1",
            "name": "id2152",
            "version": "id2195"
          }
        ],
        "first_id": "id2152:1",
        "has_more": false,
        "last_id": "id2152:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 27,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2152",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:45.753216+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2154:1",
            "name": "id2154",
            "version": "id2195"
          }
        ],
        "first_id": "id2154:1",
        "has_more": false,
        "last_id": "id2154:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2154",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:45.963266+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2156:1",
            "name": "id2156",
            "version": "id2195"
          }
        ],
        "first_id": "id2156:1",
        "has_more": false,
        "last_id": "id2156:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2156",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:46.194452+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2158:1",
            "name": "id2158",
            "version": "id2195"
          }
        ],
        "first_id": "id2158:1",
        "has_more": false,
        "last_id": "id2158:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 20,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2158",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:46.518322+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2160:1",
            "name": "id2160",
            "version": "id2195"
          }
        ],
        "first_id": "id2160:1",
        "has_more": false,
        "last_id": "id2160:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2160",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:46.692667+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2162-id2084-id1905:12",
            "name": "id2162-id2084-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2162-id2084-id1905:1",
            "name": "id2162-id2084-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2162-id2084-id1905:12",
        "has_more": false,
        "last_id": "id2162-id2084-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 25,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2162-id2084-id1905",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:46.832800+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2164-id2165-id2162-id2048:1",
            "name": "id2164-id2165-id2162-id2048",
            "version": "id2195"
          }
        ],
        "first_id": "id2164-id2165-id2162-id2048:1",
        "has_more": false,
        "last_id": "id2164-id2165-id2162-id2048:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2164-id2165-id2162-id2048",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:46.937631+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id1937-id1905:1",
            "name": "id1937-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id1937-id1905:1",
        "has_more": false,
        "last_id": "id1937-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 12,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id1937-id1905",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.065245+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2168-id2169-id1905:10",
            "name": "id2168-id2169-id1905",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2168-id2169-id1905:11",
            "name": "id2168-id2169-id1905",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2168-id2169-id1905:12",
            "name": "id2168-id2169-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2168-id2169-id1905:1",
            "name": "id2168-id2169-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2168-id2169-id1905:10",
        "has_more": false,
        "last_id": "id2168-id2169-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2168-id2169-id1905",
      "originalItemCount": 4,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.168558+00:00",
      "retainedItemCount": 4,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2171-id2172-id1905:7",
            "name": "id2171-id2172-id1905",
            "version": "id2284"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2171-id2172-id1905:8",
            "name": "id2171-id2172-id1905",
            "version": "id2287"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2171-id2172-id1905:9",
            "name": "id2171-id2172-id1905",
            "version": "id2290"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2171-id2172-id1905:10",
            "name": "id2171-id2172-id1905",
            "version": "id2293"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2171-id2172-id1905:11",
            "name": "id2171-id2172-id1905",
            "version": "id2296"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2171-id2172-id1905:12",
            "name": "id2171-id2172-id1905",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2171-id2172-id1905:1",
            "name": "id2171-id2172-id1905",
            "version": "id2195"
          }
        ],
        "first_id": "id2171-id2172-id1905:7",
        "has_more": false,
        "last_id": "id2171-id2172-id1905:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 23,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2171-id2172-id1905",
      "originalItemCount": 7,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.296396+00:00",
      "retainedItemCount": 7,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2174-id2129-id2175:1",
            "name": "id2174-id2129-id2175",
            "version": "id2195"
          }
        ],
        "first_id": "id2174-id2129-id2175:1",
        "has_more": false,
        "last_id": "id2174-id2129-id2175:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 15,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2174-id2129-id2175",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.408756+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2177-id2113:1",
            "name": "id2177-id2113",
            "version": "id2195"
          }
        ],
        "first_id": "id2177-id2113:1",
        "has_more": false,
        "last_id": "id2177-id2113:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 21,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2177-id2113",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.528938+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2179-id2180:1",
            "name": "id2179-id2180",
            "version": "id2195"
          }
        ],
        "first_id": "id2179-id2180:1",
        "has_more": false,
        "last_id": "id2179-id2180:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 12,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2179-id2180",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.652294+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2182-id2183:12",
            "name": "id2182-id2183",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2182-id2183:1",
            "name": "id2182-id2183",
            "version": "id2195"
          }
        ],
        "first_id": "id2182-id2183:12",
        "has_more": false,
        "last_id": "id2182-id2183:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 24,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2182-id2183",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.754543+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2182-id2185:12",
            "name": "id2182-id2185",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2182-id2185:1",
            "name": "id2182-id2185",
            "version": "id2195"
          }
        ],
        "first_id": "id2182-id2185:12",
        "has_more": false,
        "last_id": "id2182-id2185:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 21,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2182-id2185",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.869640+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2182-id2187:12",
            "name": "id2182-id2187",
            "version": "id2299"
          },
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2182-id2187:1",
            "name": "id2182-id2187",
            "version": "id2195"
          }
        ],
        "first_id": "id2182-id2187:12",
        "has_more": false,
        "last_id": "id2182-id2187:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 19,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2182-id2187",
      "originalItemCount": 2,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:47.996357+00:00",
      "retainedItemCount": 2,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "workflow"
            },
            "id": "id2189-id2190-id2113:1",
            "name": "id2189-id2190-id2113",
            "version": "id2195"
          }
        ],
        "first_id": "id2189-id2190-id2113:1",
        "has_more": false,
        "last_id": "id2189-id2190-id2113:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 22,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2189-id2190-id2113",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:48.133374+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "v1",
      "body": {
        "data": [
          {
            "definition": {
              "kind": "prompt"
            },
            "id": "id2192-id2084:1",
            "name": "id2192-id2084",
            "version": "id2195"
          }
        ],
        "first_id": "id2192-id2084:1",
        "has_more": false,
        "last_id": "id2192-id2084:1"
      },
      "cursorShape": {
        "colonSuffixIsDigits": true,
        "hasColon": true,
        "length": 16,
        "strictNamePattern": false,
        "type": "str"
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "versions:id2192-id2084",
      "originalItemCount": 1,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:48.306257+00:00",
      "retainedItemCount": 1,
      "retention": "All projected rows retained"
    },
    {
      "apiVersion": "2026-09-01",
      "body": {
        "value": [
          {
            "id": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2562"
          },
          {
            "id": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2422-id2423-id2424"
          },
          {
            "id": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2564-id2423-id2424"
          },
          {
            "id": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2421-id2829-id2830"
          },
          {
            "id": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2214.id2832"
          },
          {
            "id": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2214.id2218"
          },
          {
            "id": "/id2203/id2204-id2205-id2206-id2207-id2208/id2209/id2210-id2211-id2212/id2213/id2214.id2215/id2216/id2211-id2212/id2217/id2214.id2834"
          }
        ]
      },
      "httpStatus": 200,
      "method": "GET",
      "operation": "rai_policies",
      "originalItemCount": 7,
      "page": 1,
      "recordedAt": "2026-12-15T14:44:48.582569+00:00",
      "retainedItemCount": 7,
      "retention": "All projected rows retained"
    }
  ],
  "profile": "workshop",
  "projection": "Original value/data envelopes, item counts, boolean pagination and field presence retained. All identifiers use consistent synthetic aliases with delimiter structure preserved. Only allow-listed public model/SKU/status and numeric usage fields survive. No raw URLs, headers, credentials, instructions, tool definitions, prompts or response content retained. No optional index schema was requested.",
  "recordedAt": "2026-12-15T14:44:50.381828+00:00",
  "replayProjection": "All captured operation page sequences retained. Full agent/version, role and policy inventories. Models/usage are explicitly marked row excerpts. Continuation hosts/paths are rebound to the synthetic target without changing recorded query values. Unrecorded operations receive synthetic 403 responses. Cursor lengths retain original metadata but identifier text uses aliases.",
  "source": "Live read-only HTTP responses from the mapped workshop environment",
  "syntheticTarget": {
    "account": "synthetic-recording-account",
    "project": "synthetic-recording-project",
    "resource_group": "synthetic-recording-group",
    "subscription": "11111111-1111-4111-8111-111111111111"
  }
}""")


def recorded_values(body: dict[str, Any]) -> list[dict[str, Any]]:
    return body.get("value", body.get("data", []))


class RecordedHTTP:
    """Replay dated pages at the real AuditClient HTTP boundary, without sockets."""

    def __init__(self, target: assess.Target) -> None:
        self.pages: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for page in RECORDING["pages"]:
            self.pages[page["operation"]].append(page)
        account = self.pages["account"][0]["body"]
        self.registry = assess.operations(target, account["location"])
        base = f"https://{target.account}.services.ai.azure.com/api/projects/{target.project}"
        self.urls = {name: operation.url for name, operation in self.registry.items()}
        for operation in self.pages:
            if operation.startswith("versions:"):
                name = operation.split(":", 1)[1]
                self.urls[operation] = base + f"/agents/{name}/versions?api-version=v1"
        self.paths = {urlsplit(url).path: name for name, url in self.urls.items()}
        self.consumed: Counter[str] = Counter()
        self.requests: list[tuple[str, str, bool]] = []

    def request(self, method: str, url: str, **_kwargs: Any) -> SimpleNamespace:
        assert method == "GET"
        parts = urlsplit(url)
        operation = self.paths.get(parts.path)
        if operation not in self.pages:
            self.requests.append((method, operation or "unrecorded", False))
            # Explicit synthetic permission denial for missing recordings.
            return SimpleNamespace(status_code=403, json=lambda: {})
        self.requests.append((method, operation, True))
        initial = urlsplit(self.urls[operation])
        assert (parts.scheme, parts.netloc, parts.path) == (initial.scheme, initial.netloc, initial.path)
        index = self.consumed[operation]
        assert index < len(self.pages[operation]), "Replay attempted an unrecorded page"
        page = self.pages[operation][index]
        expected_query = dict(parse_qsl(initial.query, keep_blank_values=True))
        if index:
            previous = self.pages[operation][index - 1]["body"]
            continuation = previous.get("nextLink") or previous.get("next_link")
            if continuation:
                expected_query = dict(parse_qsl(urlsplit(continuation).query, keep_blank_values=True))
            else:
                assert previous["has_more"] is True
                expected_query["after"] = previous["last_id"]
        query = parse_qsl(parts.query, keep_blank_values=True)
        assert len(query) == len(dict(query))
        assert dict(query) == expected_query
        assert expected_query["api-version"] == page["apiVersion"]
        body = deepcopy(page["body"])
        for key in ("nextLink", "next_link"):
            if body.get(key):
                safe_link = urlsplit(body[key])
                body[key] = urlunsplit((initial.scheme, initial.netloc, initial.path, safe_link.query, ""))
        self.consumed[operation] += 1
        return SimpleNamespace(status_code=page["httpStatus"], json=lambda: body)

    def close(self) -> None:
        pass


def recorded_client() -> tuple[assess.AuditClient, RecordedHTTP]:
    target = assess.Target(**RECORDING["syntheticTarget"])
    http = RecordedHTTP(target)
    client = assess.AuditClient(target, http=http, token_provider=lambda _: "SYNTHETIC_NONCREDENTIAL")
    return client, http


def test_recorded_agent_and_version_inventory_consumes_every_captured_page() -> None:
    client, http = recorded_client()
    outcome = client.hosted_versions()
    expected_hosted = [row for operation, pages in http.pages.items() if operation.startswith("versions:")
                       for page in pages for row in recorded_values(page["body"])
                       if row.get("definition", {}).get("kind") == "hosted"]
    assert outcome.status == "PASS"
    assert outcome.data == expected_hosted
    expected_agents = [row for page in http.pages["agents"] for row in recorded_values(page["body"])]
    assert client.read("agents").data == expected_agents
    inventory = {operation: len(pages) for operation, pages in http.pages.items()
                 if operation == "agents" or operation.startswith("versions:")}
    assert dict(http.consumed) == inventory
    assert client.hosted_versions() is outcome
    assert dict(http.consumed) == inventory
    calls = [call for call in client.calls if call["method"] != "credential"]
    assert len(calls) == sum(inventory.values())
    assert all(call["method"] == "GET" and call["httpStatus"] == 200 and not call["inference"] for call in calls)


@pytest.mark.parametrize("operation", ["models", "usage", "roles"])
def test_recorded_arm_collections_reach_the_real_boundary(operation: str) -> None:
    client, http = recorded_client()
    client.configure_region(http.pages["account"][0]["body"]["location"])
    outcome = client.read(operation)
    assert outcome.status == "PASS"
    expected = [row for page in http.pages[operation] for row in recorded_values(page["body"])]
    assert outcome.data == expected
    assert http.consumed[operation] == len(http.pages[operation])
    assert client.read(operation) is outcome
    assert http.consumed[operation] == len(http.pages[operation])


def test_recorded_evaluators_match_the_dated_live_export_for_covered_checks() -> None:
    client, http = recorded_client()
    results = {row["id"]: row for row in assess.evaluate(client, RECORDING["profile"])}
    assert len(results) == 32
    for check, expected in RECORDING["expectedChecks"].items():
        assert {key: results[check][key] for key in ("status", "detail")} == expected, check
    assert dict(http.consumed) == {operation: len(pages) for operation, pages in http.pages.items()}
    # These operations were deliberately not recorded. Their synthetic denials
    # establish no positive evidence and are not part of the live comparison.
    assert all(results[check]["status"] == "MANUAL" for check in ("RA-F07", "RA-G01", "RA-O01"))
    assert any(not recorded for _method, _operation, recorded in http.requests)
