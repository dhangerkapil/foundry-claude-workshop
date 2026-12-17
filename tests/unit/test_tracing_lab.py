"""Offline trust-boundary tests; these do not claim Azure ingestion or Insights."""

import faulthandler
import json
import os
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from fsi_workshop import tracing_lab as lab
from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.config import ModelSpec

AGENT = "fsiws-trace-" + "a" * 20
TRACE = "b" * 32
RESOURCE = (
    "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/fixture-rg"
    "/providers/Microsoft.Insights/components/fixture-appi"
)


@pytest.fixture(autouse=True)
def _t19_test_deadline(capfd):
    """Opt-in process exit for isolated triage; shared gates retain their reports."""
    if os.environ.get("FSIWS_T19_HARD_TEST_DEADLINE") != "1":
        yield
        return
    with capfd.disabled():
        trace_fd = os.dup(sys.stderr.fileno())
    try:
        faulthandler.dump_traceback_later(90, file=trace_fd, exit=True)
        yield
    finally:
        faulthandler.cancel_dump_traceback_later()
        os.close(trace_fd)


@pytest.fixture(autouse=True)
def no_live_receipt_overwrite(monkeypatch):
    writer = Mock()
    monkeypatch.setattr(lab, "write_receipt", writer)
    return writer


def test_project_mutations_do_not_have_hidden_transport_retries(monkeypatch):
    module = ModuleType("azure.ai.projects")
    module.AIProjectClient = Mock()
    monkeypatch.setitem(sys.modules, "azure.ai.projects", module)
    monkeypatch.setattr(lab, "assert_no_key_credentials", lambda: None)
    endpoint = "https://fixture.services.ai.azure.com/api/projects/fixture"
    monkeypatch.setattr(lab, "get_config", lambda: (
        SimpleNamespace(project_endpoint=endpoint), SimpleNamespace(foundry=None),
    ))
    credential = object()
    monkeypatch.setattr(lab, "get_credential", lambda: credential)
    lab.project_client()
    module.AIProjectClient.assert_called_once_with(
        endpoint=endpoint, credential=credential, retry_total=0,
    )


def test_trace_lookup_is_bound_to_exact_run():
    query = lab.ingestion_query(AGENT, TRACE)
    assert f"operation_Id == '{TRACE}'" in query
    assert f"== '{AGENT}'" in query
    assert "distinct span_id" in query
    assert all(value in query for value in ("invoke_agent", "chat", "execute_tool"))


@pytest.mark.parametrize("agent,trace", [
    (AGENT + "' | take 1", TRACE), ("existing-agent", TRACE),
    (AGENT, "0" * 32), (AGENT, TRACE + "'"),
])
def test_kql_identifier_injection_is_rejected(agent, trace):
    with pytest.raises(ValueError):
        lab.ingestion_query(agent, trace)


@pytest.mark.parametrize("model", ["claude-sonnet-5-5", "unknown", "not-a-judge", "gpt-5.5evil"])
def test_non_gpt55_judge_is_rejected_before_submission(model):
    project = Mock()
    with pytest.raises(ValueError, match="operator-verified"):
        lab.analyze_traces(project, AGENT, "judge-alias", model, operation_id="0" * 32)
    project.agent_insight_monitors.create.assert_not_called()


@pytest.mark.parametrize("model", ["gpt-5.5", "gpt-5.10", "gpt-6-luna"])
def test_verified_gpt_family_accepts_deployment_alias(model):
    lab.validate_judge("judge-alias", model)


def test_manual_trace_content_is_redacted():
    content = json.loads(lab._messages("user", "Email trainee@example.org; SSN 123-45-6789"))
    exported = content[0]["parts"][0]["content"]
    assert "trainee@example.org" not in exported
    assert "123-45-6789" not in exported


def test_fixture_reads_only_current_synthetic_policy():
    fixture = lab.policy_fixture()
    assert fixture["doc_id"] == "POL-GRP-001"
    assert "SYNTHETIC DATA" in fixture["text"]
    assert "$100" in fixture["text"]
    assert len(fixture["text"]) <= 8_000


@pytest.mark.parametrize(("stop", "text"), [("max_tokens", "Truncated"), ("end_turn", " ")])
def test_incomplete_policy_draft_is_metered_but_not_saved_as_success(
    monkeypatch, no_live_receipt_overwrite, stop, text,
):
    trace = pytest.importorskip("opentelemetry.trace")
    tracer = MagicMock()
    span = tracer.start_as_current_span.return_value.__enter__.return_value
    span.get_span_context.return_value.trace_id = 1
    monkeypatch.setattr(trace, "get_tracer", lambda _: tracer)
    client = Mock()
    client.with_options.return_value = client
    client.messages.create.return_value = SimpleNamespace(
        usage={"input_tokens": 20, "output_tokens": 350}, stop_reason=stop,
        content=[SimpleNamespace(type="text", text=text)],
    )
    model = ModelSpec(deployment="fixture", model_id="claude-haiku-5-5")
    monkeypatch.setattr(lab, "workshop_client", lambda _: (client, model, None))
    guard = BudgetGuard(max_requests=2)
    with pytest.raises(RuntimeError, match="policy draft"):
        lab.trace_policy_answer(SimpleNamespace(name=AGENT, version="1"), guard=guard)
    assert guard.usage.requests == 1 and guard.usage.output_tokens == 350
    assert client.messages.create.call_args.kwargs["max_tokens"] == 1_024
    assert client.messages.create.call_args.kwargs["thinking"] == {"type": "disabled"}
    client.with_options.assert_called_once_with(max_retries=0)
    client.close.assert_called_once()
    no_live_receipt_overwrite.assert_not_called()


@pytest.fixture
def tracing_setup_dependencies(monkeypatch):
    """Public API fakes: setup tests never import exporters or create worker threads."""
    trace = ModuleType("opentelemetry.trace")
    trace.ProxyTracerProvider = type("ProxyTracerProvider", (), {})
    current = [trace.ProxyTracerProvider()]
    trace.get_tracer_provider = lambda: current[0]
    trace.set_tracer_provider = Mock(side_effect=lambda provider: current.__setitem__(0, provider))
    otel = ModuleType("opentelemetry")
    otel.trace = trace
    microsoft = ModuleType("microsoft.opentelemetry")
    microsoft.use_microsoft_opentelemetry = Mock()
    azure_export = ModuleType("azure.monitor.opentelemetry.exporter")
    exporter = Mock()
    azure_export.AzureMonitorTraceExporter = Mock(return_value=exporter)
    instrumentation = ModuleType("opentelemetry.instrumentation.anthropic")
    instrumentor = Mock()
    instrumentation.AnthropicInstrumentor = Mock(return_value=instrumentor)
    resources = ModuleType("opentelemetry.sdk.resources")
    resources.Resource = SimpleNamespace(create=Mock(return_value=object()))
    sdk_trace = ModuleType("opentelemetry.sdk.trace")
    sdk_trace.TracerProvider = type("TracerProvider", (), {
        "add_span_processor": lambda self, processor: None,
        "shutdown": lambda self: None,
    })
    provider = Mock(spec=sdk_trace.TracerProvider)
    provider_factory = Mock(return_value=provider)
    processors = ModuleType("opentelemetry.sdk.trace.export")
    processors.BatchSpanProcessor = Mock(return_value=object())

    def configure_distro(**kwargs):
        installed = provider_factory(resource=kwargs["resource"])
        installed._active_span_processor = SimpleNamespace(_span_processors=list(kwargs["span_processors"]))
        for processor in kwargs["span_processors"]:
            installed.add_span_processor(processor)
        trace.set_tracer_provider(installed)

    microsoft.use_microsoft_opentelemetry.side_effect = configure_distro
    for name, value in {
        "opentelemetry": otel, "opentelemetry.trace": trace,
        "microsoft.opentelemetry": microsoft, "azure.monitor.opentelemetry.exporter": azure_export,
        "opentelemetry.instrumentation.anthropic": instrumentation,
        "opentelemetry.sdk.resources": resources, "opentelemetry.sdk.trace": sdk_trace,
        "opentelemetry.sdk.trace.export": processors,
    }.items():
        monkeypatch.setitem(sys.modules, name, value)
    for key in list(lab.os.environ):
        if key.startswith("OTEL_EXPORTER_OTLP"):
            monkeypatch.delenv(key)
    # Track kernel-level changes so they cannot leak to the next test.
    for key in ("TRACELOOP_TRACE_CONTENT", "AZURE_TRACING_GEN_AI_CONTENT_RECORDING_ENABLED",
                "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", "OTEL_LOGS_EXPORTER",
                "OTEL_METRICS_EXPORTER", "MICROSOFT_OTEL_SDKSTATS_DISABLED",
                "APPLICATIONINSIGHTS_STATSBEAT_DISABLED_ALL"):
        monkeypatch.setenv(key, "fixture-previous")
    connection = "InstrumentationKey=00000000-0000-0000-0000-000000000001"
    project = SimpleNamespace(
        telemetry=SimpleNamespace(get_application_insights_connection_string=Mock(return_value=connection)),
        agents=SimpleNamespace(create_version=Mock()),
    )
    credential = object()
    monkeypatch.setattr(lab, "get_credential", lambda: credential)
    return SimpleNamespace(trace=trace, current=current, microsoft=microsoft, exporter=exporter,
                           exporter_factory=azure_export.AzureMonitorTraceExporter, provider=provider,
                           provider_factory=provider_factory, processor_factory=processors.BatchSpanProcessor,
                           instrumentor=instrumentor, project=project, connection=connection, credential=credential)


def test_tracing_uses_explicit_project_exporter_and_restores_ambient_settings(monkeypatch, tracing_setup_dependencies):
    deps = tracing_setup_dependencies
    monkeypatch.setenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "invalid-ambient-placeholder")
    monkeypatch.setenv("APPINSIGHTS_INSTRUMENTATIONKEY", "unrelated-ambient-key")

    def construct(**kwargs):
        assert lab.os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"] == deps.connection
        assert "APPINSIGHTS_INSTRUMENTATIONKEY" not in lab.os.environ
        assert kwargs == {"connection_string": deps.connection, "credential": deps.credential,
                          "disable_offline_storage": True}
        return deps.exporter

    deps.exporter_factory.side_effect = construct
    assert lab.configure_tracing(deps.project) is deps.provider
    deps.exporter_factory.assert_called_once()
    deps.processor_factory.assert_called_once_with(deps.exporter)
    deps.provider.add_span_processor.assert_called_once_with(deps.processor_factory.return_value)
    deps.trace.set_tracer_provider.assert_called_once_with(deps.provider)
    deps.instrumentor.instrument.assert_called_once_with(tracer_provider=deps.provider)
    kwargs = deps.microsoft.use_microsoft_opentelemetry.call_args.kwargs
    assert kwargs["enable_azure_monitor"] is False
    assert kwargs["disable_tracing"] is False
    assert kwargs["span_processors"] == [deps.processor_factory.return_value]
    assert all(kwargs[key] is True for key in ("disable_logging", "disable_metrics", "enable_console"))
    assert all(kwargs[key] is False for key in ("enable_a365", "enable_spectra"))
    assert lab.os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"] == "invalid-ambient-placeholder"
    assert lab.os.environ["APPINSIGHTS_INSTRUMENTATIONKEY"] == "unrelated-ambient-key"
    deps.provider.shutdown.assert_not_called()
    deps.project.agents.create_version.assert_not_called()


def test_exporter_failure_stops_before_instrumentation_or_registration(monkeypatch, tracing_setup_dependencies):
    deps = tracing_setup_dependencies
    monkeypatch.setenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "ambient-placeholder")
    deps.exporter_factory.side_effect = ValueError("Synthetic connection-secret must stay hidden")
    with pytest.raises(RuntimeError, match="exporter initialization failed") as exc:
        lab.configure_tracing(deps.project)
    assert "connection-secret" not in str(exc.value)
    assert exc.value.__suppress_context__ is True
    assert lab.os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"] == "ambient-placeholder"
    deps.provider_factory.assert_not_called()
    deps.microsoft.use_microsoft_opentelemetry.assert_not_called()
    deps.instrumentor.instrument.assert_not_called()
    deps.project.agents.create_version.assert_not_called()


def test_existing_tracing_provider_stops_before_connection_read(tracing_setup_dependencies):
    deps = tracing_setup_dependencies
    deps.current[0] = object()
    with pytest.raises(RuntimeError, match="fresh notebook kernel"):
        lab.configure_tracing(deps.project)
    deps.project.telemetry.get_application_insights_connection_string.assert_not_called()
    deps.exporter_factory.assert_not_called()
    deps.instrumentor.instrument.assert_not_called()


def test_provider_install_failure_shuts_down_owned_pipeline(tracing_setup_dependencies):
    deps = tracing_setup_dependencies
    processor = Mock()
    deps.processor_factory.return_value = processor
    deps.trace.set_tracer_provider.side_effect = None
    with pytest.raises(RuntimeError, match="was not installed"):
        lab.configure_tracing(deps.project)
    processor.shutdown.assert_called_once()
    deps.instrumentor.instrument.assert_not_called()
    deps.project.agents.create_version.assert_not_called()


def test_distro_failure_after_install_shuts_down_its_provider(tracing_setup_dependencies):
    deps = tracing_setup_dependencies
    configure = deps.microsoft.use_microsoft_opentelemetry.side_effect

    def install_then_raise(**kwargs):
        configure(**kwargs)
        raise RuntimeError("Synthetic failure after provider install")

    deps.microsoft.use_microsoft_opentelemetry.side_effect = install_then_raise
    with pytest.raises(RuntimeError, match="after provider install"):
        lab.configure_tracing(deps.project)
    deps.provider.shutdown.assert_called_once()
    deps.instrumentor.instrument.assert_not_called()


def test_unrelated_provider_is_not_accepted_or_shut_down(tracing_setup_dependencies):
    deps = tracing_setup_dependencies
    processor = Mock()
    deps.processor_factory.return_value = processor
    # Use the same SDK provider type without our processor attached.
    unrelated = Mock(spec=deps.provider.__class__)
    unrelated._active_span_processor = SimpleNamespace(_span_processors=[])
    deps.microsoft.use_microsoft_opentelemetry.side_effect = lambda **kwargs: deps.current.__setitem__(0, unrelated)
    with pytest.raises(RuntimeError, match="explicit Azure Monitor processor"):
        lab.configure_tracing(deps.project)
    processor.shutdown.assert_called_once()
    unrelated.shutdown.assert_not_called()
    deps.instrumentor.instrument.assert_not_called()


def test_ingestion_never_accepts_partial_query(monkeypatch):
    import requests

    credential = Mock()
    credential.get_token.return_value.token = "unit-test-token"
    monkeypatch.setattr(lab, "get_credential", lambda: credential)
    response = Mock()
    response.json.return_value = {"error": {"code": "PartialError"}, "tables": []}
    send = Mock(return_value=response)
    monkeypatch.setattr(requests, "post", send)
    with pytest.raises(RuntimeError, match="incomplete ingestion"):
        lab.wait_for_trace_ingestion(AGENT, TRACE, RESOURCE)
    assert send.call_args.args[0].startswith("https://api.loganalytics.azure.com/v1/subscriptions/")
    credential.get_token.assert_called_once_with(lab.LOGS_SCOPE)


def test_ingestion_requires_root_chat_and_tool_before_success(monkeypatch):
    import requests

    credential = Mock()
    credential.get_token.return_value.token = "unit-test-token"
    monkeypatch.setattr(lab, "get_credential", lambda: credential)
    response = Mock()
    response.json.side_effect = [
        {"tables": [{"columns": [{"name": k} for k in ("roots", "chats", "tools")],
                     "rows": [[1, 1, 0]]}]},
        {"tables": [{"columns": [{"name": k} for k in ("roots", "chats", "tools")],
                     "rows": [[1, 1, 1]]}]},
    ]
    send = Mock(return_value=response)
    monkeypatch.setattr(requests, "post", send)
    monkeypatch.setattr(lab.time, "sleep", lambda _: None)
    assert lab.wait_for_trace_ingestion(AGENT, TRACE, RESOURCE) == {"roots": 1, "chats": 1, "tools": 1}
    assert send.call_count == 2


@pytest.mark.parametrize("terminal", ["succeeded", "failed"])
def test_insights_polls_sdk_status_values_and_records_terminal_state(
    monkeypatch, no_live_receipt_overwrite, terminal,
):
    from azure.ai.projects.models import JobStatus

    project = Mock()
    ops = project.agent_insight_monitors
    ops.create.return_value = SimpleNamespace(id="test-monitor", enabled=False)
    ops.begin_create_run.return_value.details = {"run_id": "test-run"}
    result = Mock(traces_analyzed=1)
    result.as_dict.return_value = {"traces_analyzed": 1}
    ops.get_run.side_effect = [
        SimpleNamespace(status=JobStatus.QUEUED),
        SimpleNamespace(status=JobStatus.IN_PROGRESS),
        Mock(status=JobStatus(terminal), result=result),
    ]
    monkeypatch.setattr(lab.time, "sleep", lambda _: None)
    if terminal == "failed":
        with pytest.raises(RuntimeError, match="ended with status failed"):
            lab.analyze_traces(project, AGENT, "judge-alias", "gpt-5.5", operation_id="0" * 32)
    else:
        receipt = lab.analyze_traces(project, AGENT, "judge-alias", "gpt-5.5", operation_id="0" * 32)
        assert receipt["status"] == "succeeded"
    assert no_live_receipt_overwrite.call_args.args[1]["status"] == terminal
    assert ops.get_run.call_count == 3
    ops.begin_create_run.assert_called_once()


def test_zero_trace_insights_cannot_pass(no_live_receipt_overwrite):
    project = Mock()
    ops = project.agent_insight_monitors
    ops.create.return_value = SimpleNamespace(id="test-monitor", enabled=False)
    poller = ops.begin_create_run.return_value
    poller.details = {"run_id": "test-run"}
    result = Mock(traces_analyzed=0)
    result.as_dict.return_value = {"traces_analyzed": 0}
    ops.get_run.return_value = SimpleNamespace(status="succeeded", result=result)
    with pytest.raises(RuntimeError, match="without analyzing"):
        lab.analyze_traces(project, AGENT, "judge-alias", "gpt-6-luna", operation_id="0" * 32)
    assert ops.create.call_args.kwargs["enabled"] is False
    assert ops.begin_create_run.call_args.kwargs["operation_id"] == "0" * 32
    assert no_live_receipt_overwrite.call_count == 4


def test_uncertain_monitor_creation_cannot_silently_resubmit(monkeypatch):
    project = Mock()
    project.agent_insight_monitors.create.side_effect = TimeoutError("response lost")
    receipts = []
    monkeypatch.setattr(lab, "write_receipt", lambda _name, value: receipts.append(dict(value)))
    with pytest.raises(TimeoutError):
        lab.analyze_traces(project, AGENT, "judge-alias", "gpt-5.5", operation_id="0" * 32)
    assert receipts[-1]["status"] == "monitor_create_pending"
    with pytest.raises(RuntimeError, match="creation outcome is unknown"):
        lab.analyze_traces(
            project, AGENT, "judge-alias", "gpt-5.5", operation_id="0" * 32,
            resume=receipts[-1],
        )
    assert project.agent_insight_monitors.create.call_count == 1
    project.agent_insight_monitors.begin_create_run.assert_not_called()


def test_saved_insights_run_resumes_without_cloud_mutation():
    project = Mock()
    ops = project.agent_insight_monitors
    ops.get.return_value = SimpleNamespace(
        id="existing-monitor", enabled=False, agent_name=AGENT, model_deployment_name="judge-alias",
    )
    result = Mock(traces_analyzed=1)
    result.as_dict.return_value = {"traces_analyzed": 1}
    ops.get_run.return_value = SimpleNamespace(status="succeeded", result=result)
    resume = {"agent_name": AGENT, "monitor_id": "existing-monitor", "run_id": "existing-run",
              "judge_deployment": "judge-alias", "judge_model": "gpt-6-luna", "operation_id": "0" * 32}
    receipt = lab.analyze_traces(
        project, AGENT, "judge-alias", "gpt-6-luna", operation_id="0" * 32, resume=resume,
    )
    assert receipt["status"] == "succeeded"
    ops.create.assert_not_called()
    ops.begin_create_run.assert_not_called()
    ops.get_run.assert_called_once_with("existing-monitor", "existing-run")


def test_unexpected_scheduling_blocks_run():
    project = Mock()
    project.agent_insight_monitors.create.return_value = SimpleNamespace(id="test-monitor", enabled=True)
    with pytest.raises(RuntimeError, match="unexpectedly enabled"):
        lab.analyze_traces(project, AGENT, "judge-alias", "gpt-5.5", operation_id="0" * 32)
    project.agent_insight_monitors.begin_create_run.assert_not_called()


def test_existing_otlp_destination_blocks_telemetry_setup(monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "https://collector.example.org")
    project = Mock()
    with pytest.raises(ValueError, match="ambient OTLP"):
        lab.configure_tracing(project)
    project.telemetry.get_application_insights_connection_string.assert_not_called()


def test_budget_failure_prevents_negative_model_request(monkeypatch):
    client = Mock()
    client.with_options.return_value = client
    model = ModelSpec(deployment="test", model_id="claude-haiku-5-5")
    monkeypatch.setattr(lab, "workshop_client", lambda _: (client, model, None))
    guard = BudgetGuard(max_requests=0)
    with pytest.raises(BudgetExceeded):
        lab.unsupported_sampling_probe(guard=guard)
    client.messages.create.assert_not_called()


def test_accepted_sampling_records_cost_then_fails(monkeypatch):
    client = Mock()
    client.with_options.return_value = client
    client.messages.create.return_value = SimpleNamespace(usage={"input_tokens": 4, "output_tokens": 2})
    model = ModelSpec(deployment="test", model_id="claude-haiku-5-5")
    monkeypatch.setattr(lab, "workshop_client", lambda _: (client, model, None))
    guard = BudgetGuard(max_requests=2)
    with pytest.raises(AssertionError, match="Sampling was accepted"):
        lab.unsupported_sampling_probe(guard=guard)
    assert guard.usage.requests == 1
    client.with_options.assert_called_once_with(max_retries=0)
    client.close.assert_called_once()
    assert client.messages.create.call_args.kwargs["extra_body"] == {"temperature": 0.1}
    assert "temperature" not in client.messages.create.call_args.kwargs


@pytest.mark.parametrize("error_text,accepted", [
    ("temperature is not supported for this model", True),
    ("API version is invalid", False),
])
def test_negative_probe_requires_parameter_specific_service_error(monkeypatch, error_text, accepted):
    import httpx
    from anthropic import BadRequestError

    client = Mock()
    client.with_options.return_value = client
    response = httpx.Response(400, request=httpx.Request("POST", "https://example.invalid/messages"))
    client.messages.create.side_effect = BadRequestError(error_text, response=response, body={})
    model = ModelSpec(deployment="test", model_id="claude-haiku-5-5")
    monkeypatch.setattr(lab, "workshop_client", lambda _: (client, model, None))
    guard = BudgetGuard(max_requests=2)
    if accepted:
        assert lab.unsupported_sampling_probe(guard=guard)["status"] == 400
    else:
        with pytest.raises(RuntimeError, match="did not identify"):
            lab.unsupported_sampling_probe(guard=guard)
    assert guard.usage.requests == 1
    client.with_options.assert_called_once_with(max_retries=0)
    client.close.assert_called_once()


@pytest.mark.parametrize("timeout", [0, -1, 1201, float("nan"), float("inf")])
def test_invalid_insights_deadline_cannot_create_paid_work(timeout):
    project = Mock()
    with pytest.raises(ValueError, match="Insights timeout"):
        lab.analyze_traces(
            project, AGENT, "judge-alias", "gpt-6-luna",
            operation_id="0" * 32, timeout_seconds=timeout,
        )
    project.agent_insight_monitors.create.assert_not_called()


def test_resume_checks_remote_monitor_ownership_before_polling():
    project = Mock()
    ops = project.agent_insight_monitors
    ops.get.return_value = SimpleNamespace(
        id="existing-monitor", enabled=False, agent_name="another-agent",
        model_deployment_name="judge-alias",
    )
    resume = {"agent_name": AGENT, "monitor_id": "existing-monitor", "run_id": "existing-run",
              "judge_deployment": "judge-alias", "judge_model": "gpt-6-luna", "operation_id": "0" * 32}
    with pytest.raises(PermissionError, match="different agent or judge"):
        lab.analyze_traces(
            project, AGENT, "judge-alias", "gpt-6-luna", operation_id="0" * 32, resume=resume,
        )
    ops.get_run.assert_not_called()
    ops.begin_create_run.assert_not_called()


def test_malformed_saved_receipt_is_not_treated_as_permission_to_resubmit(monkeypatch, tmp_path):
    monkeypatch.setattr(lab, "repo_root", lambda: tmp_path)
    path = tmp_path / ".artifacts" / "evaluate" / "test.json"
    path.parent.mkdir(parents=True)
    assert lab.read_receipt("test") is None
    path.write_text("{", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        lab.read_receipt("test")
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        lab.read_receipt("test")


def test_exporter_uses_entra_and_disables_automatic_content(tracing_setup_dependencies):
    deps = tracing_setup_dependencies
    assert lab.configure_tracing(deps.project) is deps.provider
    assert deps.exporter_factory.call_args.kwargs["credential"] is deps.credential
    assert deps.exporter_factory.call_args.kwargs["disable_offline_storage"] is True
    kwargs = deps.microsoft.use_microsoft_opentelemetry.call_args.kwargs
    assert kwargs["enable_sensitive_data"] is False
    assert kwargs["disable_logging"] is True
    assert lab.os.environ["TRACELOOP_TRACE_CONTENT"] == "false"
    assert lab.os.environ["AZURE_TRACING_GEN_AI_CONTENT_RECORDING_ENABLED"] == "false"
    assert lab.os.environ["OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"] == "false"
    assert lab.os.environ["OTEL_METRICS_EXPORTER"] == "none"
    assert lab.os.environ["APPLICATIONINSIGHTS_STATSBEAT_DISABLED_ALL"] == "true"
    deps.instrumentor.instrument.assert_called_once_with(tracer_provider=deps.provider)
