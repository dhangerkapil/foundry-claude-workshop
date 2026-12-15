"""Probe 13: does Agent Framework's AnthropicFoundryClient emit ``gen_ai.agent.id``?

Foundry identifies an external agent from the OpenTelemetry attribute
``gen_ai.agent.id``. This probe wraps the beta ``AnthropicFoundryClient`` (on
the workshop's Entra-only ``AsyncAnthropicFoundry`` client) in an Agent
Framework ``Agent`` with an explicit id, runs one tiny request with the
framework's instrumentation on and sensitive data off, and records which spans
carry ``gen_ai.agent.id`` in an in-memory exporter. Nothing is exported off the
machine.

Run it with an environment that has the pinned Agent Framework extras
(``agent-framework-core``, ``agent-framework-anthropic``) and
``opentelemetry-sdk``::

    python scripts/probes/p13_otel_agent_id.py
"""

from __future__ import annotations

import argparse
import asyncio
from importlib import metadata
from typing import Any

from _common import deployment, utc_now, write_receipt

AGENT_ID = "fsiws-t9-otel-probe"


async def run(role: str) -> dict[str, Any]:
    from agent_framework import Agent
    from agent_framework.foundry import AnthropicFoundryClient
    from agent_framework.observability import enable_instrumentation
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from fsi_workshop.clients import build_async_client

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    enable_instrumentation(enable_sensitive_data=False, force=True)

    model = deployment(role)
    anthropic = build_async_client()
    try:
        agent = Agent(
            AnthropicFoundryClient(anthropic_client=anthropic, model=model),
            "Reply tersely.", id=AGENT_ID, name="fsiws-t9-otel-probe",
            description="T9 probe: Claude agent identity in OpenTelemetry spans.",
        )
        response = await agent.run("Reply with the single word OK.", options={"max_tokens": 16})
    finally:
        await anthropic.close()
    provider.force_flush()
    spans = [{
        "name": span.name,
        "kind": str(span.kind),
        "attributes": {key: value for key, value in (span.attributes or {}).items()
                       if key.startswith("gen_ai.")},
    } for span in exporter.get_finished_spans()]
    return {
        "model": model,
        "text": response.text,
        "usage": str(getattr(response, "usage_details", None)),
        "spans": spans,
        "spans_with_agent_id": [s["name"] for s in spans if "gen_ai.agent.id" in s["attributes"]],
        "agent_id_values": sorted({str(s["attributes"]["gen_ai.agent.id"]) for s in spans
                                   if "gen_ai.agent.id" in s["attributes"]}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", default="small")
    args = parser.parse_args()
    versions = {name: metadata.version(name) for name in (
        "agent-framework-core", "agent-framework-anthropic", "anthropic", "opentelemetry-sdk")}
    result = asyncio.run(run(args.role))
    path = write_receipt("p13-otel-agent-id", {"probe": "p13-otel-agent-id", "at": utc_now(),
                                               "versions": versions, **result})
    print("versions:", versions)
    for span in result["spans"]:
        print(f"span {span['name']!r}: {span['attributes']}")
    print("spans with gen_ai.agent.id:", result["spans_with_agent_id"], result["agent_id_values"])
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
