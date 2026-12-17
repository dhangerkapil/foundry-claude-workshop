"""Readback checks for the scoped raiPolicies the notebook 49 provisioning driver creates.

Kept out of ``hosted_lab`` so the staged hosted runtime (and its content hash) is unchanged.
"""

from __future__ import annotations

from typing import Any


def policy_readback_matches(wanted: dict[str, Any], actual: dict[str, Any]) -> bool:
    """Check a raiPolicies readback against the payload this lab sent.

    The service adds its own default filters (for example purview, DefenderForAI and
    Indirect Attack) and an ``action`` field to every filter. Every requested filter
    must read back with all of its requested fields unchanged. Every other requested
    property, including the whole egress policy, must match exactly.
    """
    got = actual.get("properties", {})
    for key, value in wanted["properties"].items():
        if key != "contentFilters":
            if got.get(key) != value:
                return False
            continue
        filters = got.get(key)
        if not isinstance(filters, list):
            return False
        for requested in value:
            if not any(isinstance(row, dict) and all(row.get(k) == v for k, v in requested.items())
                       for row in filters):
                return False
    return True
