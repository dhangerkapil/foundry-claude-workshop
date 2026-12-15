"""Isolated actual-library wiring check; network and credentials are denied.

Invoked by test_tracing_distro_integration in a fresh interpreter. Attachment
spies call the real factories and distro; no cloud ingestion is claimed.
"""
from __future__ import annotations

import atexit
import faulthandler
import hashlib
import json
import os
import socket
import sys
import threading
import time
import uuid
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / ".artifacts/t19/trace53-sdk-offline" / uuid.uuid4().hex
DIRECTORY.mkdir(parents=True, exist_ok=False)
RECEIPT = DIRECTORY / "receipt.json"
report = {"status": "starting", "started_utc": datetime.now(UTC).isoformat(),
          "scope": "Actual installed library wiring only; no spans, model calls or Azure project requests",
          "source_sha256": hashlib.sha256((ROOT / "src/fsi_workshop/tracing_lab.py").read_bytes()).hexdigest(),
          "network_attempts": [], "credential_calls": 0, "project_connection_reads": 0}
lock = threading.Lock()


def save():
    target = RECEIPT.with_suffix(".tmp")
    with target.open("w", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(target, RECEIPT)


def forbid(kind):
    def denied(*args, **kwargs):
        # No addresses, headers, credentials or connection strings enter logs.
        with lock:
            report["network_attempts"].append({"kind": kind, "at": datetime.now(UTC).isoformat()})
        raise RuntimeError("Network access forbidden in the offline SDK wiring check")
    return denied


save()
faulthandler.dump_traceback_later(75, exit=True)


def final_boundary_receipt():
    # Registered before SDK imports, so it runs after their atexit callbacks.
    if report["network_attempts"] or report["credential_calls"]:
        report.update(status="failed", error_type="OfflineBoundaryViolation",
                      error="SDK attempted network or credential work; all outbound access was denied")
    report["process_cleanup_checked_utc"] = datetime.now(UTC).isoformat()
    save()
    faulthandler.cancel_dump_traceback_later()
    if report["status"] != "succeeded":
        os._exit(1)


atexit.register(final_boundary_receipt)
# These are process-local guards, installed before any SDK import. They remain
# active until process exit, including during all worker cleanup and atexit work.
socket.socket.connect = forbid("socket.connect")
socket.socket.connect_ex = forbid("socket.connect_ex")
socket.socket.sendto = forbid("socket.sendto")
socket.create_connection = forbid("socket.create_connection")
socket.getaddrinfo = forbid("socket.getaddrinfo")
socket.gethostbyname = forbid("socket.gethostbyname")
socket.gethostbyname_ex = forbid("socket.gethostbyname_ex")
socket.gethostbyaddr = forbid("socket.gethostbyaddr")
for key in tuple(os.environ):
    if key.startswith("OTEL_EXPORTER_OTLP"):
        os.environ.pop(key)
os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"] = "invalid-synthetic-ambient-placeholder"
os.environ["APPINSIGHTS_INSTRUMENTATIONKEY"] = "unrelated-synthetic-ambient-key"
sys.path.insert(0, str(ROOT / "src"))
provider = None
instrumentor = None
captures = {"exporters": [], "processors": [], "attachments": []}

try:
    print("Offline actual SDK import with process-wide network denial", flush=True)
    import azure.monitor.opentelemetry.exporter as azure_export
    import httpx
    import httpx2
    import microsoft.opentelemetry as microsoft_otel
    import opentelemetry.sdk.trace.export as processor_module
    import requests
    from opentelemetry import trace
    from opentelemetry.instrumentation.anthropic import AnthropicInstrumentor
    from opentelemetry.sdk.trace import TracerProvider

    from fsi_workshop import tracing_lab as lab

    requests.Session.request = forbid("requests.Session.request")
    httpx.Client.send = forbid("httpx.Client.send")
    httpx.AsyncClient.send = forbid("httpx.AsyncClient.send")
    httpx2.Client.send = forbid("httpx2.Client.send")
    httpx2.AsyncClient.send = forbid("httpx2.AsyncClient.send")
    real_exporter = azure_export.AzureMonitorTraceExporter
    real_processor = processor_module.BatchSpanProcessor
    real_processor_init = real_processor.__init__
    real_add = TracerProvider.add_span_processor
    real_distro = microsoft_otel.use_microsoft_opentelemetry
    distro_active = False

    def distro_spy(**kwargs):
        global distro_active
        assert kwargs["disable_tracing"] is False
        assert kwargs["enable_azure_monitor"] is False
        assert kwargs["enable_console"] is True
        assert len(kwargs["span_processors"]) == 1
        distro_active = True
        try:
            result = real_distro(**kwargs)
            captures["distro_provider"] = trace.get_tracer_provider()
            return result
        finally:
            distro_active = False

    microsoft_otel.use_microsoft_opentelemetry = distro_spy

    def exporter_spy(*args, **kwargs):
        result = real_exporter(*args, **kwargs)
        assert kwargs["credential"] is credential and kwargs["disable_offline_storage"] is True
        captures["exporters"].append(result)
        return result

    def processor_init_spy(self, exporter, *args, **kwargs):
        real_processor_init(self, exporter, *args, **kwargs)
        captures["processors"].append((self, exporter))

    def add_spy(self, processor):
        assert distro_active, "The Microsoft distro must own processor attachment"
        captures["attachments"].append((self, processor))
        return real_add(self, processor)

    class InertCredential:
        def get_token(self, *args, **kwargs):
            report["credential_calls"] += 1
            raise RuntimeError("Credential acquisition forbidden in offline wiring check")

    credential = InertCredential()
    lab.get_credential = lambda: credential
    azure_export.AzureMonitorTraceExporter = exporter_spy
    real_processor.__init__ = processor_init_spy
    TracerProvider.add_span_processor = add_spy
    connection = "InstrumentationKey=00000000-0000-0000-0000-000000000001"

    def synthetic_connection():
        report["project_connection_reads"] += 1
        return connection

    project = SimpleNamespace(telemetry=SimpleNamespace(
        get_application_insights_connection_string=synthetic_connection))
    assert isinstance(trace.get_tracer_provider(), trace.ProxyTracerProvider), "Check requires a fresh process"
    print("Constructing actual exporter and pipeline without creating spans", flush=True)
    provider = lab.configure_tracing(project)
    assert isinstance(provider, TracerProvider) and trace.get_tracer_provider() is provider
    assert len(captures["exporters"]) == 1
    assert captures["distro_provider"] is provider
    exporter = captures["exporters"][0]
    processor, attached_exporter = next(item for item in captures["processors"] if item[1] is exporter)
    assert isinstance(exporter, real_exporter) and isinstance(processor, real_processor)
    assert attached_exporter is exporter and (provider, processor) in captures["attachments"]
    assert all(item[0] is provider for item in captures["attachments"])
    assert len(captures["attachments"]) == 2, "Explicit Azure processor plus documented console processor"
    instrumentor = AnthropicInstrumentor()
    assert instrumentor.is_instrumented_by_opentelemetry is True
    assert os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"] == "invalid-synthetic-ambient-placeholder"
    assert os.environ["APPINSIGHTS_INSTRUMENTATIONKEY"] == "unrelated-synthetic-ambient-key"
    try:
        lab.configure_tracing(project)
    except RuntimeError as exc:
        assert "fresh notebook kernel" in str(exc)
    else:
        raise AssertionError("A second configure call did not reject the existing provider")
    assert report["project_connection_reads"] == 1 and report["credential_calls"] == 0
    report["versions"] = {name: version(name) for name in (
        "microsoft-opentelemetry", "azure-monitor-opentelemetry-exporter",
        "opentelemetry-sdk", "opentelemetry-instrumentation-anthropic",
    )}
    report.update(status="checks_completed", provider_installed=True, microsoft_distro_created_provider=True, public_factory_spies_verified=True,
                  ambient_restored=True, second_setup_rejected=True, spans_created=0)
except BaseException as exc:
    report.update(status="failed", error_type=type(exc).__name__, error=str(exc))
    raise
finally:
    try:
        if instrumentor is not None and instrumentor.is_instrumented_by_opentelemetry:
            instrumentor.uninstrument()
        if provider is not None:
            provider.shutdown()
            report["provider_shutdown"] = True
        else:
            for exporter in captures["exporters"]:
                exporter.shutdown()
        # Allow already-created worker cleanup to reach the process-wide guard.
        time.sleep(0.25)
        if report["network_attempts"] or report["credential_calls"]:
            report.update(status="failed", error_type="OfflineBoundaryViolation",
                          error="SDK attempted network or credential work; all outbound access was denied")
        elif report["status"] == "checks_completed":
            report["status"] = "succeeded"
    finally:
        report["completed_utc"] = datetime.now(UTC).isoformat()
        save()
        print(json.dumps({"status": report["status"], "network_attempts": len(report["network_attempts"]),
                          "credential_calls": report["credential_calls"], "receipt": str(RECEIPT)}), flush=True)
if report["status"] != "succeeded":
    raise SystemExit(1)
