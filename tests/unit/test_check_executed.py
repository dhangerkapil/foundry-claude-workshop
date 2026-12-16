"""Guard the network-evidence markers in `scripts/check_executed.py`.

`check_executed.py` is itself a validation gate: it audits executed notebooks
and reports any that produced no evidence of reaching the service. A gate that
reports wrongly is worse than no gate, because people learn to ignore it.

It has failed that way once. The marker set was built entirely from Messages
API helper output (`usage: in N out N stop=...`), so the three Agent Service
labs - which drive the control plane and print agent ids, run states and
version tables instead of token counts - were all reported as having made no
network call, despite taking 30 to 100 seconds and creating real agents in the
project.

These tests pin both directions, because widening a marker set is the obvious
fix and over-widening it is the obvious next bug: a marker so generic that a
deliberately-local notebook matches it would turn the gate green everywhere and
hide a notebook that had quietly stopped calling anything.

The sample strings below preserve the shapes observed in real executed output,
but all server-minted identifiers are placeholders. They are checked in
`tests/unit` rather than against `.artifacts/executed` because that directory is
gitignored, so an artifact-driven test would skip in CI - precisely where a
wrong marker set does the most damage.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from check_executed import (  # noqa: E402
    LOCAL_BY_DESIGN,
    NETWORK_MARKERS,
    has_network_evidence,
    has_skip_evidence,
)

# Sanitized fragments shaped like .artifacts/executed output after a live run.
MESSAGES_API_OUTPUT = [
    "usage: in 16 out 4 stop=end_turn | 412 ms",
    '{"input_tokens": 812, "output_tokens": 96}',
    "cache_read 1024 cache_creation 0",
    "msg_01ABCdefGHIjklMNOpqrs",
]

AGENTS_API_OUTPUT = [
    # Notebook 34 - legacy Assistants incompatibility demo. Split into single-marker fragments
    # so that dropping any one marker fails a test. A combined JSON blob would
    # still match on a sibling marker and hide the regression.
    '"assistant_id": "asst_EXAMPLE_NOT_A_LIVE_IDENTIFIER"',
    '{"deployment": "claude-sonnet-5-5", "create_status": 200}',
    '"run_status": "failed"',
    "Requested API is currently not supported Request ID: EXAMPLE-REQUEST-ID",
    # Notebook 35 - toolbox versions
    '"id": "toolbox_EXAMPLE_NOT_A_LIVE_IDENTIFIER",',
    "fsi-claude-toolbox (default version 3)",
    # Notebook 36 - hosted agent identity and version table
    "  principal_id: 00000000-0000-0000-0000-000000000000",
    "fsi-hosted-analyst             Messages API       versions 2:active, 1:active",
]

# Output from the two notebooks that are local by design. Nothing here reaches
# an inference or agent endpoint, so none of it may count as evidence.
LOCAL_ONLY_OUTPUT = [
    # 08/2 - redaction happens before the call, which is the whole lesson
    "redacted 3 spans: ACCOUNT, SSN, EMAIL",
    "scan found PII in the customer field but not in the memo field",
    # 01/1 - answered from the Azure control plane via `az`, not inference
    "deployment claude-sonnet-5-5 found in resource group",
    "capability: chatCompletion, hosting: Hosted on Azure",
    "sku capacity 20, model format Anthropic",
]


@pytest.mark.parametrize("sample", MESSAGES_API_OUTPUT)
def test_messages_api_output_counts_as_network_evidence(sample: str) -> None:
    assert has_network_evidence(sample), (
        f"Messages API output no longer recognised: {sample!r}"
    )


@pytest.mark.parametrize("sample", AGENTS_API_OUTPUT)
def test_agents_api_output_counts_as_network_evidence(sample: str) -> None:
    """The regression that prompted this file.

    Every string here is a server-minted id or state. If one stops matching,
    the corresponding Agent Service lab silently starts reporting that it made
    no network call.
    """
    assert has_network_evidence(sample), (
        f"Agent Service output no longer recognised: {sample!r}"
    )


@pytest.mark.parametrize("sample", LOCAL_ONLY_OUTPUT)
def test_local_only_output_is_not_mistaken_for_network_evidence(sample: str) -> None:
    """The opposite failure: markers so broad the gate can never fail.

    Both notebooks in LOCAL_BY_DESIGN legitimately produce no network
    evidence. If a new marker matches their output, the allowlist stops being
    load-bearing and a genuinely broken notebook would pass unnoticed.
    """
    assert not has_network_evidence(sample), (
        f"marker set is too broad - local output counted as network: {sample!r}"
    )


def test_network_markers_are_lowercase() -> None:
    """`audit` lowercases the blob before matching.

    A marker containing a capital letter therefore never fires, and does so
    silently - it looks like coverage while contributing nothing. This was a
    real defect: `"Request ID"` was added as a marker and could not match.
    """
    offenders = [m for m in NETWORK_MARKERS if m != m.lower()]
    assert not offenders, (
        f"markers must be lowercase or they can never match: {offenders}"
    )


def test_local_by_design_entries_carry_a_reason() -> None:
    """An allowlist without reasons becomes a place to hide broken notebooks."""
    for path, reason in LOCAL_BY_DESIGN.items():
        assert len(reason.strip()) > 40, f"{path}: needs a real justification"


@pytest.mark.parametrize(
    "sample",
    [
        "LIVE CALLS SKIPPED: CredentialUnavailableError",
        "Skipped live refusal probe because the Foundry client is unavailable.",
        "Claude Code CLI: NOT FOUND",
        "Claude Agent SDK container is not deployed.",
        "No GPT control deployment is visible to this identity.",
    ],
)
def test_omitted_live_paths_count_as_skip_evidence(sample: str) -> None:
    assert has_skip_evidence(sample)


@pytest.mark.parametrize(
    "sample",
    [
        "Deployment-time content filtering is not available for this Claude path.",
        "Capabilities unavailable on this hosting type: 14.",
        "Skipped. Run `python scripts/deploy_hosted_agent.py` instead.",
    ],
)
def test_limitation_prose_is_not_mistaken_for_a_skipped_live_path(sample: str) -> None:
    assert not has_skip_evidence(sample)
