"""GenAI tracing of local Sessions, through the Observability SDK the process configured."""

from collections.abc import Callable

from opentelemetry import propagate

from mistralai.observability.otel.sdk import require_configured
from mistralai.vibe.harness.app_server.session import AgentConfig
from mistralai.vibe.harness.runtime.genai import GenAIAgentIdentity, GenAIRootTraceParent
from mistralai.vibe.harness.runtime.genai_telemetry_sink import GenAITelemetrySink
from mistralai.vibe.harness.runtime.observability import ObservabilityEvent
from mistralai.vibe_agents.session_workflow.commands import CommandObservability

from ..app import config as app_config


class LocalGenAITracing:
    """Trace each local root Turn as GenAI spans.

    It never configures the Observability SDK: spans go wherever the caller's
    ``observability.configure(...)`` sends them, through its redaction. Until the process
    configures it, nothing is traced.
    """

    def __init__(self, *, include_content: bool, agent_description: Callable[[str], str | None]) -> None:
        self._sink = GenAITelemetrySink(include_content=include_content)
        self._agent_description = agent_description

    def emit(self, event: ObservabilityEvent) -> None:
        if _observability_configured():
            self._sink.emit(event)

    def trace_parent(self, *, session_id: str, turn_id: str, agent_config: AgentConfig) -> GenAIRootTraceParent | None:
        if not _observability_configured():
            return None
        # A Turn is submitted in the caller's await chain, so its current span, if any, links the trace.
        carrier: dict[str, str] = {}
        propagate.inject(carrier)
        # Session command validation drops a trace context Harness spans cannot carry,
        # such as an oversized tracestate, so the Turn is still traced, unlinked.
        observability = CommandObservability(
            dora_tracing_enabled=True,
            traceparent=carrier.get("traceparent"),
            tracestate=carrier.get("tracestate"),
        )
        return GenAIRootTraceParent.for_turn(
            enabled=True,
            traceparent=observability.traceparent,
            tracestate=observability.tracestate,
            conversation_id=None,
            session_id=session_id,
            turn_id=turn_id,
            agent=GenAIAgentIdentity.of(
                name=agent_config.name, id=None, description=self._agent_description(session_id)
            ),
        )


def local_genai_tracing(agent_description: Callable[[str], str | None]) -> LocalGenAITracing | None:
    """The tracing of a local runtime, or ``None`` unless the process opted in to local tracing."""

    settings = app_config.get_app_settings()
    if not (settings.local_tracing_enabled and settings.studio_tracing_enabled):
        return None
    # Content is opt-in locally, as in the Observability SDK: only an explicit setting turns it on.
    include_content = (
        "studio_tracing_include_content" in settings.model_fields_set and settings.studio_tracing_include_content
    )
    return LocalGenAITracing(include_content=include_content, agent_description=agent_description)


def _observability_configured() -> bool:
    # Checked on each use: the process may configure the Observability SDK after the runtime starts.
    try:
        require_configured()
    except RuntimeError:
        return False
    return True
