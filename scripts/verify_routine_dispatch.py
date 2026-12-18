"""Verify notebook 50 from private receipts and a scoped AzureDiagnostics export.

Run offline with --evidence-dir pointing at the facilitator's evidence bundle.
Never print service identifiers or response bodies. Exit nonzero on any gap.
The usage event and the stored response have different correlation IDs. Bind
the former to the Messages request, then use the journalled agent identity,
the exact response path and the single-dispatch cell window for attribution.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

Record = dict[str, Any]


def require(condition: bool) -> None:
    if not condition:
        raise ValueError("Incomplete or ambiguous dispatch evidence")


def timestamp(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    require(result.utcoffset() is not None)
    return result


def measure(rows: list[Record], *, start: datetime, end: datetime, routine: str,
            response: str, principal: str) -> tuple[int, int]:
    """Reject competing events before checking the expected caller and paths."""
    require(bool(principal and routine and response) and start < end)
    require(all(start <= timestamp(row["TimeGenerated"]) <= end for row in rows))
    dispatch, = [r for r in rows if r["path"].endswith(":dispatch_async")]
    messages, = [r for r in rows if r["path"] == "/anthropic/v1/messages"]
    usage, = [r for r in rows if r["hasUsage"]]
    create, = [r for r in rows if r["path"].endswith("/storage/responses")]
    write, = [r for r in rows if "/storage/responses/" in r["path"]]
    path = dispatch["path"]
    require(bool(re.fullmatch(r"/api/projects/[^/]+/routines/" + re.escape(routine) + ":dispatch_async", path)))
    project = path.split("/routines/")[0]
    require(create["path"] == project + "/storage/responses")
    require(write["path"] == create["path"] + "/" + response and write["hasResp"] is True)
    require(all(r["actor"] == principal for r in (messages, create, write)))
    require(usage["caller"] == principal and usage["model"] == "claude-haiku-5-5")
    require(bool(messages["CorrelationId"]) and usage["CorrelationId"] == messages["CorrelationId"])
    require(messages["OperationName"] == "Root_Wildcard_Post" and create["ResultSignature"] == "201")
    require(all(r["OperationName"] == "Projects_Wildcard_Post" for r in (dispatch, create, write)))
    require(all(r["ResultSignature"] == "200" for r in (dispatch, messages, usage, write)))
    times = [timestamp(r["TimeGenerated"]) for r in (dispatch, messages, usage, create, write)]
    require(times == sorted(times))
    require(any(r["path"] == project + "/routines/" + routine + "/runs"
                and r["ResultSignature"] == "200" and timestamp(r["TimeGenerated"]) > times[-1] for r in rows))
    require(all(type(usage[k]) is int and usage[k] > 0 for k in ("tin", "tout")))
    require(usage["tout"] <= 800)
    return usage["tin"], usage["tout"]


def verify(folder: Path) -> Record:
    """Reproduce the measured row without a connection, a model send or a dispatch."""
    def read(name: str, digest: str | None = None) -> Any:
        data = (folder / name).read_bytes()
        if digest is not None:
            require(hashlib.sha256(data).hexdigest() == digest)
        return json.loads(data)

    row = read("original.json")
    review = read("acceptance-review.json", row["acceptance_review_sha256"])
    receipt = read("receipt.json", review["receipt_sha256"])
    notebook = read("executed.ipynb", review["evidence_sha256"])
    require(row["number"] == receipt["number"] == review["number"] == 50)
    require(row["candidate_commit"] == receipt["candidate_commit"] == review["candidate_commit"])
    require(row["job_id"] == "J821" and row["candidate_commit"].startswith("15cbece"))
    require(receipt["source_sha256"] == review["source_sha256"] and receipt["source_unchanged"] is True)
    require(receipt["runner_exit_code"] == receipt["check_executed_exit_code"] == 0)
    require(receipt["acceptance"]["full_notebook"] is True and not receipt["errors"])
    cell, = [c for c in notebook["cells"] if "manual_dispatch_completed" in str(c.get("outputs", []))]
    require("manual_dispatch_completed': True" in str(cell["outputs"]) and "enabled': False" in str(cell["outputs"]))
    timing = cell["metadata"]["execution"]
    start, end = timestamp(timing["iopub.execute_input"]), timestamp(timing["iopub.status.idle"])
    require(timestamp(receipt["started_at"]) <= start < end <= timestamp(receipt["finished_at"]))

    original = read("stored-response-50-dispatch.json")
    agent = read("agent.json")
    require(agent["name"] == original["agent"] == receipt["row_env"]["FSIWS_HOSTED_AGENT_NAME"])
    principal = agent["identity_rbac"]["principal_id"]
    require(agent["identity_rbac"]["assignment"]["properties"]["principalId"] == principal)
    ids = read("readback50.json")
    require(ids["response"] == original["response_id"] and ids["agent"] == agent["name"])
    require(original["source"] == f"routine run {ids['run']} {ids['dispatch']}")
    require(ids["run"] in row["reconciliation"]["ledger"]["reconciliation_evidence"])
    require(f"run {ids['run'][:8]} phase completed" in str(review["observed_controls"]))
    require("403" in original["error"])
    routine, = [s.split()[1] for s in row["created_resources"] if s.startswith("routine ")]
    export = read("join50.json")
    require(export["status"] == 200 and not export.get("partial"))
    counts = read("logs50.json")["results"]
    require(all(c["status"] == 200 and not c["partial"] for c in counts))
    require(sum(r[1] for c in counts for table in c["tables"] for r in table["rows"]) == len(export["rows"]))
    dispatch = measure(export["rows"], start=start, end=end, routine=routine,
                       response=ids["response"], principal=principal)

    # The later foreground request has its own ID and body. A configuration
    # read from the same agent before dispatch accounted for zero model calls.
    config, draft = read("stored-responses-50.json")
    events = [json.loads(line) for line in (folder / "usage-evidence.jsonl").read_text().splitlines()]
    first, last = [event for event in events if event["status"] == 200]
    require(timestamp(first["ts"]) < start and end < timestamp(last["ts"]) <= timestamp(receipt["finished_at"]))
    for event, result in ((first, config), (last, draft)):
        require(event["attempt_id"] == receipt["attempt_id"] and result["agent"] == agent["name"])
        require(result["status"] == "completed" and event["response_id"] == result["retrieved_id"]
                == result["response_id"] != ids["response"])
    require(config["model_calls"] == 0 and first["response_id"] != last["response_id"])
    body = draft["body_usage"]
    require(body["model"] == "claude-haiku-5-5" and body["stop_reason"] == "end_turn")
    foreground = body["input_tokens"], body["output_tokens"]
    require(all(type(n) is int and n > 0 for n in foreground))

    def cost(tokens: tuple[int, int]) -> Decimal:
        return (Decimal("0.10") * tokens[0] + Decimal("0.50") * tokens[1]) / 1_000_000

    require(cost(foreground) == Decimal(str(body["claude_cost_usd"])))
    return {"window_seconds": (end - start).total_seconds(), "dispatch_tokens": dispatch,
            "draft_tokens": foreground, "dispatch_usd": str(cost(dispatch)), "draft_usd": str(cost(foreground)),
            "total_usd": str(cost(dispatch) + cost(foreground)), "dispatch_reached_cap": dispatch[1] == 800,
            "dispatch_body": "HTTP 403. Content and possible truncation remain unverified."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    try:
        result = verify(parser.parse_args().evidence_dir)
    except (OSError, ArithmeticError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        print("Held. Missing, malformed or ambiguous notebook 50 evidence.")
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
