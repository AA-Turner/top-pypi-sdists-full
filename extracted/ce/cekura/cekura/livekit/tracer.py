"""
LiveKit tracer for Cekura observability platform
Captures transcripts, tool calls, metrics, and recordings from LiveKit Agent sessions
"""

import asyncio
import inspect
import json
import logging
import os
import threading
import time
import uuid
from functools import wraps
from typing import Any, Dict, Optional

from livekit.agents import RunContext, ToolError, function_tool

from .._utils import OTEL_GRPC_CHANNEL_OPTIONS, CekuraApiClient, safe_json_value
from ._egress import EgressManager

try:
    # Keep OTel optional for customers who do not enable LiveKit tracing. When
    # present, subclassing the SDK interface keeps this processor compatible
    # with lifecycle hooks added by newer OTel SDK releases.
    from opentelemetry.sdk.trace import SpanProcessor as _SpanProcessor
except ImportError:
    _SpanProcessor = object

# API Configuration
WEBHOOK_ENDPOINT = "/test_framework/v1/livekit-webhook/"
OBSERVABILITY_ENDPOINT = "/observability/v1/livekit/observe/"
TOOLS_ENDPOINT = "/test_framework/v1/aiagents/{agent_id}/tools/"
API_TIMEOUT = 30
API_MAX_RETRIES = 2
MAX_CAPTURED_LOG_BYTES = 1_000_000
MAX_METRICS_PER_TYPE = 5_000
MAX_SESSION_REPORT_BYTES = 10 * 1024 * 1024
EXPORT_TIMEOUT_SECONDS = 8.0
EXPORT_ATTEMPT_TIMEOUT_SECONDS = 3.0
EXPORT_MAX_RETRIES = 1
OTEL_FLUSH_TIMEOUT_SECONDS = 1.0
OTEL_PROVIDER_FLUSH_TIMEOUT_MILLIS = 800
MOCK_TOOL_TIMEOUT_SECONDS = 3.0
MOCK_TOOL_OPERATION_TIMEOUT_SECONDS = MOCK_TOOL_TIMEOUT_SECONDS + 0.5
# A mock reply may be configured to arrive up to 5 s late.
MOCK_TOOL_CALL_TIMEOUT_SECONDS = 10.0
# Identifies the call to Cekura's mock endpoint, which keeps per-call state for it.
MOCK_SESSION_HEADER = "X-Cekura-Mock-Session"
# The state every call starts in; entries may answer only in given states.
MOCK_INITIAL_STATE = "start"
# The mock endpoint's reply when no configured input matches.
MOCK_NO_MATCH_DETAIL = "No matching input found for the provided data"
# After the mock endpoint is unreachable, serve locally for this long before retrying it.
MOCK_ENDPOINT_RETRY_AFTER_SECONDS = 60.0

# OTel Configuration
OTEL_SERVICE_NAME = "cekura-livekit-sdk"
OTEL_SESSION_SPAN_NAME = "agent_session"

logger = logging.getLogger("cekura")


def _serialized_json_size(value: Any) -> int:
    """Return the UTF-8 size produced by the API client's JSON encoder."""
    return len(json.dumps(value).encode("utf-8"))


def _cap_session_report(
    report: Dict[str, Any], max_bytes: int = MAX_SESSION_REPORT_BYTES
) -> Dict[str, Any]:
    """Bound a disposable report copy in place while retaining transcript context."""
    original_size = _serialized_json_size(report)
    if original_size <= max_bytes:
        return report

    truncation = {
        "applied": True,
        "original_bytes": original_size,
        "max_bytes": max_bytes,
        "events_removed": 0,
        "chat_history_items_removed": 0,
    }
    report["_cekura_truncation"] = truncation

    events = report.get("events")
    if isinstance(events, list):
        truncation["events_removed"] = len(events)
        report["events"] = []

    if _serialized_json_size(report) <= max_bytes:
        return report

    chat_history = report.get("chat_history")
    items = chat_history.get("items") if isinstance(chat_history, dict) else None
    if isinstance(items, list):
        original_items = items

        def retain_head_and_tail(count: int) -> list:
            head_count = (count + 1) // 2
            tail_count = count // 2
            return original_items[:head_count] + (
                original_items[-tail_count:] if tail_count else []
            )

        low, high = 0, len(original_items)
        while low < high:
            candidate = (low + high + 1) // 2
            chat_history["items"] = retain_head_and_tail(candidate)
            truncation["chat_history_items_removed"] = len(original_items) - candidate
            if _serialized_json_size(report) <= max_bytes:
                low = candidate
            else:
                high = candidate - 1

        chat_history["items"] = retain_head_and_tail(low)
        truncation["chat_history_items_removed"] = len(original_items) - low

    if _serialized_json_size(report) > max_bytes:
        retained_fields = {"chat_history", "events", "_cekura_truncation"}
        removed_fields = [key for key in report if key not in retained_fields]
        for key in removed_fields:
            report.pop(key, None)
        if removed_fields:
            truncation["session_report_fields_removed"] = removed_fields

    if _serialized_json_size(report) > max_bytes:
        retained_chat_history = report.get("chat_history")
        retained_items = (
            retained_chat_history.get("items", [])
            if isinstance(retained_chat_history, dict)
            else []
        )
        if isinstance(retained_items, list):
            truncation["chat_history_items_removed"] += len(retained_items)
        report["chat_history"] = {"items": []}
        truncation["chat_history_normalized"] = True

    if _serialized_json_size(report) > max_bytes:
        report = {
            "_cekura_truncation": {
                "applied": True,
                "original_bytes": original_size,
                "max_bytes": max_bytes,
                "session_report_replaced": True,
            }
        }

    return report


class _TraceIdCaptureSpanProcessor(_SpanProcessor):
    """Capture the LiveKit agent-session trace ID without depending on OTel at import time."""

    def __init__(self, tracer: "LiveKitTracer"):
        self._tracer = tracer

    def on_start(self, span, parent_context=None) -> None:
        pass

    def on_ending(self, span) -> None:
        pass

    def _on_ending(self, span) -> None:
        pass

    def on_end(self, span) -> None:
        if getattr(span, "name", None) != OTEL_SESSION_SPAN_NAME:
            return

        try:
            span_context = span.get_span_context()
            if span_context and span_context.trace_id:
                trace_id = format(span_context.trace_id, "032x")
                attributes = getattr(span, "attributes", None) or {}
                room_name = attributes.get("livekit.room.name")
                self._tracer._record_trace_id(room_name, trace_id)
        except Exception as e:
            logger.debug(f"Could not capture LiveKit trace ID: {e}")

    def shutdown(self) -> None:
        pass

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


class SessionLogHandler(logging.Handler):
    """
    Custom logging handler that captures logs and stores them with session context.
    Thread-safe handler that appends logs directly to session_data.
    """

    def __init__(
        self,
        session_id: str,
        session_data_dict: Dict[str, Any],
        max_bytes: int = MAX_CAPTURED_LOG_BYTES,
    ):
        """
        Initialize the log handler.

        Args:
            session_id: Unique session identifier
            session_data_dict: Reference to the specific session's data dict in tracer.session_data
        """
        super().__init__()
        self.session_id = session_id
        self.session_data_dict = session_data_dict
        self.max_bytes = max_bytes
        self._lock = threading.Lock()

        # Initialize logs list if not present
        with self._lock:
            if 'logs' not in self.session_data_dict:
                self.session_data_dict['logs'] = []
            self.session_data_dict.setdefault('log_bytes', 0)
            self.session_data_dict.setdefault('logs_dropped', 0)

    def emit(self, record: logging.LogRecord):
        """
        Handle a log record by adding it to session_data with session metadata.
        Thread-safe implementation using a lock.

        Args:
            record: LogRecord to process
        """
        try:
            # Skip logs below INFO level
            if record.levelno < logging.INFO:
                return

            # Build log entry
            log_entry = {
                'timestamp': record.created,
                'level': record.levelname,
                'logger': record.name,
                'message': record.getMessage()
            }

            # Thread-safe append
            with self._lock:
                estimated_bytes = len(str(log_entry).encode("utf-8", errors="replace"))
                if self.session_data_dict['log_bytes'] + estimated_bytes > self.max_bytes:
                    self.session_data_dict['logs_dropped'] += 1
                    return
                self.session_data_dict['logs'].append(log_entry)
                self.session_data_dict['log_bytes'] += estimated_bytes
        except Exception:
            # Silently ignore errors to avoid breaking the application
            # Do NOT use logger here to avoid infinite recursion
            pass


class LiveKitTracer:
    """
    LiveKit tracer for automatic metrics collection and analysis using the Cekura platform.

    Provides two entry points for different use cases:
    - track_session(): For simulation/test calls from Cekura with mock tool injection
    - observe_session(): For monitoring live production calls with audio recording

    Both methods automatically collect transcripts, tool calls, metrics, and session metadata
    for analysis in the Cekura platform.

    Usage:
        import os
        from cekura.livekit import LiveKitTracer

        cekura = LiveKitTracer(
            api_key=os.getenv("CEKURA_API_KEY"),
            agent_id=123,
        )

        @server.rtc_session(agent_name="my_agent")
        async def entrypoint(ctx: agents.JobContext):
            assistant = YourAssistant()
            session = agents.AgentSession(...)

            # Track simulation calls with mock tool injection
            await cekura.track_session(ctx, session, assistant)

            # Observe production calls with audio recording
            await cekura.observe_session(ctx, session)

            await session.start(room=ctx.room, agent=assistant)
    """

    def __init__(
        self,
        api_key: str,
        agent_id: int,
        host: str = "https://api.cekura.ai",
        enabled: Optional[bool] = None,
        otel_endpoint: str = "https://otel.cekura.ai",
        enable_otel_traces: bool = True,
    ):
        """
        Initialize LiveKit tracer for metrics collection and analysis.

        Args:
            api_key: API key for authentication with Cekura platform
            agent_id: Unique identifier for your agent from Cekura dashboard
            host: API host URL (default: https://api.cekura.ai)
            enabled: Enable/disable tracer. Defaults to True if not set.
            otel_endpoint: OTel Collector gRPC endpoint for trace export
            enable_otel_traces: Enable OpenTelemetry trace export (default: True)
        """
        self.api_key = api_key
        self.agent_id = agent_id
        self.host = host
        self._api = CekuraApiClient(host, api_key)
        # Monotonic time before which mock tools skip Cekura's endpoint after it was unreachable.
        self._mock_endpoint_retry_at = 0.0
        self._egress = EgressManager(self._api, agent_id)
        self.enabled = enabled if enabled is not None else True

        # OTel is initialized lazily inside a LiveKit job so job/room metadata is
        # available and the batch-export worker is not created before process fork.
        self._otel_endpoint = otel_endpoint
        self._enable_otel_traces = enable_otel_traces
        self._otel_setup_attempted = False
        self._otel_setup_success = False
        self._otel_provider = None
        self._otel_trace_id: Optional[str] = None
        self._otel_trace_ids: Dict[str, str] = {}
        self._otel_trace_id_lock = threading.Lock()
        self._otel_flush_lock = threading.Lock()

        # Session storage
        self.session_data = {}
        self._session_lifecycle_lock = asyncio.Lock()

    def _setup_otel(self, ctx) -> bool:
        """Configure LiveKit's tracer provider once for the current job."""
        if not self._enable_otel_traces:
            return False
        if self._otel_setup_success:
            return True
        if self._otel_setup_attempted:
            return False

        self._otel_setup_attempted = True

        try:
            from livekit.agents.telemetry import set_tracer_provider
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import BatchSpanProcessor
        except ImportError:
            logger.debug(
                "OpenTelemetry dependencies not installed. "
                "Install with: pip install 'cekura[livekit]'"
            )
            self._otel_setup_attempted = False
            return False

        provider = None
        try:
            from cekura import __version__

            resource = Resource.create({
                "service.name": OTEL_SERVICE_NAME,
                "service.version": __version__,
                "cekura.sdk.version": __version__,
            })
            provider = TracerProvider(resource=resource)
            provider.add_span_processor(_TraceIdCaptureSpanProcessor(self))

            exporter = OTLPSpanExporter(
                endpoint=self._otel_endpoint,
                insecure=self._otel_endpoint.startswith("http://"),
                headers=(
                    ("x-cekura-api-key", self.api_key),
                    ("x-cekura-agent-id", str(self.agent_id)),
                ),
                channel_options=OTEL_GRPC_CHANNEL_OPTIONS,
            )
            provider.add_span_processor(BatchSpanProcessor(exporter))

            metadata = {
                "cekura.agent.id": str(self.agent_id),
                "cekura.sdk.version": __version__,
            }

            room = getattr(ctx, "room", None)
            room_name = getattr(room, "name", None)
            if room_name:
                metadata["livekit.room.name"] = room_name
                metadata["cekura.session.id"] = room_name

            job = getattr(ctx, "job", None)
            job_id = getattr(job, "id", None)
            if job_id:
                metadata["livekit.job.id"] = job_id

            agent_name = getattr(job, "agent_name", None)
            if agent_name:
                metadata["livekit.agent.name"] = agent_name

            set_tracer_provider(provider, metadata=metadata)
            self._otel_provider = provider
            self._otel_setup_success = True
            logger.info(f"OTel tracing initialized, exporting to {self._otel_endpoint}")
            return True
        except Exception as e:
            logger.error(f"Failed to set up OTel tracing: {e}")
            if provider is not None:
                try:
                    provider.shutdown()
                except Exception:
                    pass
            self._otel_setup_attempted = False
            return False

    def _record_trace_id(self, room_name: Optional[str], trace_id: str) -> None:
        """Store trace correlation without assigning one room's trace to another."""
        with self._otel_trace_id_lock:
            if room_name:
                self._otel_trace_ids[room_name] = trace_id
            active = list(self.session_data.values())
            if room_name:
                for data in active:
                    if data.get('room_name') == room_name:
                        data['otel_trace_id'] = trace_id
            elif len(active) == 1:
                active[0]['otel_trace_id'] = trace_id
            self._otel_trace_id = trace_id

    def _trace_id_for_session(self, session_id: str) -> Optional[str]:
        with self._otel_trace_id_lock:
            data = self.session_data.get(session_id, {})
            trace_id = data.get('otel_trace_id')
            if trace_id:
                return trace_id
            room_name = data.get('room_name')
            if room_name:
                return self._otel_trace_ids.get(room_name)
            return self._otel_trace_id if len(self.session_data) == 1 else None

    async def _flush_otel(self) -> None:
        """Flush pending LiveKit spans without shutting down LiveKit's provider early."""
        if not self._otel_setup_success or self._otel_provider is None:
            return

        try:
            def flush():
                with self._otel_flush_lock:
                    self._otel_provider.force_flush(
                        timeout_millis=OTEL_PROVIDER_FLUSH_TIMEOUT_MILLIS
                    )

            await asyncio.wait_for(
                asyncio.to_thread(flush),
                timeout=OTEL_FLUSH_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            logger.debug("OTel flush exceeded %.1fs", OTEL_FLUSH_TIMEOUT_SECONDS)
        except Exception as e:
            logger.debug(f"OTel flush failed: {e}")



    def is_simulation_call(self, ctx) -> bool:
        """
        Check if this is a simulation call by looking for scenario_id in job metadata.

        Args:
            ctx: LiveKit JobContext

        Returns:
            True if simulation call, False otherwise
        """
        if hasattr(ctx, 'job') and ctx.job and hasattr(ctx.job, 'metadata'):
            try:
                import json
                job_metadata_str = ctx.job.metadata
                if job_metadata_str and job_metadata_str.strip():
                    job_metadata = json.loads(job_metadata_str)
                    if 'scenario_id' in job_metadata:
                        logger.info(f"Detected simulation call (scenario_id: {job_metadata.get('scenario_id')})")
                        return True
            except (json.JSONDecodeError, Exception) as e:
                logger.debug(f"Could not parse job metadata: {e}")
        return False

    def get_simulation_data(self, ctx) -> Dict[str, Any]:
        """
        Extract simulation data populated by Cekura when running simulation calls.

        This data is ONLY present when running LiveKit WebRTC calls from the Cekura platform.
        It will be empty for calls made using phone numbers.

        The returned dictionary contains fields like scenario_id, run_id, test_profile_data, and
        additional_config (corresponding to the LiveKit config added in agent settings).

        Args:
            ctx: LiveKit JobContext

        Returns:
            Dictionary containing simulation metadata, or empty dict if not a simulation

        Example:
            {
                "scenario_id": 123,
                "run_id": 456,
                "test_profile_data": {
                    "customer_name": "John Doe",
                    "account_number": "ACC-12345"
                },
                "additional_config": {
                    "sample_key": "sample_value"
                }
            }
        """
        result = {}

        # Extract job metadata
        if hasattr(ctx, 'job') and ctx.job and hasattr(ctx.job, 'metadata'):
            try:
                import json
                job_metadata_str = ctx.job.metadata
                if job_metadata_str and job_metadata_str.strip():
                    job_metadata = json.loads(job_metadata_str)
                    # Add job metadata fields directly to result
                    if isinstance(job_metadata, dict):
                        for key, value in job_metadata.items():
                            # Use safe JSON serialization
                            serialized_value = safe_json_value(value)
                            if serialized_value is not None:
                                result[key] = serialized_value
            except (json.JSONDecodeError, Exception) as e:
                logger.warning(f"Could not parse job metadata: {e}")

        # Prefer metadata from the connected room, but fall back to the room
        # snapshot included in the job dispatch. Immediately after connect(),
        # LiveKit may not have populated ctx.room.metadata yet even though the
        # dispatch snapshot already contains the room metadata.
        room_metadata_sources = []
        connected_room = getattr(ctx, 'room', None)
        connected_room_metadata = getattr(connected_room, 'metadata', None)
        if connected_room_metadata and connected_room_metadata.strip():
            room_metadata_sources.append(connected_room_metadata)

        job = getattr(ctx, 'job', None)
        job_room = getattr(job, 'room', None)
        job_room_metadata = getattr(job_room, 'metadata', None)
        if (
            job_room_metadata
            and job_room_metadata.strip()
            and job_room_metadata not in room_metadata_sources
        ):
            room_metadata_sources.append(job_room_metadata)

        for room_metadata_str in room_metadata_sources:
            try:
                import json
                room_metadata = json.loads(room_metadata_str)
                # Use safe JSON serialization for room metadata
                serialized_room_metadata = safe_json_value(room_metadata)
                if serialized_room_metadata is not None:
                    result['additional_config'] = serialized_room_metadata
                    break
            except (json.JSONDecodeError, Exception) as e:
                logger.warning(f"Could not parse room metadata: {e}")

        return result

    def _install_log_capture(self, session_id: str, ctx, capture_logs: bool = True) -> None:
        """
        Install custom log handler to capture all logs with session context.

        Args:
            session_id: Session ID
            ctx: LiveKit JobContext
            capture_logs: Whether to enable log capture (default: True)
        """
        if not capture_logs:
            return

        # Check if this session's handler already exists to prevent duplicates.
        root_logger = logging.getLogger()
        for handler in root_logger.handlers:
            if (
                isinstance(handler, SessionLogHandler)
                and handler.session_id == session_id
            ):
                logger.debug(f"Log capture handler already installed, skipping for session {session_id}")
                return

        # Create and install handler
        handler = SessionLogHandler(
            session_id=session_id,
            session_data_dict=self.session_data[session_id]
        )
        handler.setLevel(logging.INFO)

        # Add to root logger (this captures all logs that propagate)
        root_logger.addHandler(handler)
        self.session_data[session_id]['log_handler'] = handler

        logger.debug(f"Log capture installed for session {session_id}")

    def _remove_log_capture(self, session_id: str) -> None:
        """Remove the handler owned by a completed or failed session."""
        data = self.session_data.get(session_id)
        handler = data.get('log_handler') if data else None
        if handler is None:
            return
        try:
            logging.getLogger().removeHandler(handler)
            handler.close()
        except Exception:
            pass
        finally:
            data.pop('log_handler', None)

    def _patch_session_start_for_text_mode(self, session, session_id: Optional[str] = None) -> None:
        """
        Patch session.start() to automatically inject text mode room_options.
        Also overrides session's STT, TTS, VAD, and turn_detection to None for text-only mode.

        Args:
            session: LiveKit AgentSession instance
        """
        if getattr(session, '_cekura_text_mode_patched', False):
            return

        from livekit.agents import room_io

        # LiveKit's AgentSession.__init__ stores these as `self._x = x or None`, so the
        # session-level slot is contractually `Instance | None`. Newer livekit-agents
        # (>=1.6) dereference `self.stt.capabilities` after a None-check that treats
        # `NOT_GIVEN` as present, which crashes with `AttributeError` on `NotGiven`.
        # None matches LiveKit's own convention and is safe on older versions too.
        original_attributes = {}
        for name in ('_stt', '_tts', '_vad', '_turn_detection'):
            if hasattr(session, name):
                original_attributes[name] = getattr(session, name)
                setattr(session, name, None)

        logger.debug("Audio components (STT, TTS, VAD, turn_detection) disabled for text mode")

        # Store original start method
        original_start = session.start

        # Create wrapper that always injects room_options for text mode
        @wraps(original_start)
        async def patched_start(*args, **kwargs):
            caller_kwargs = dict(kwargs)
            try:
                room_options = kwargs.get('room_options')
                if room_options is None:
                    room_options = room_io.RoomOptions(
                        audio_input=False,
                        audio_output=False,
                    )
                else:
                    room_options.audio_input = False
                    room_options.audio_output = False
                kwargs['room_options'] = room_options
                logger.debug("Injected text mode room_options (audio_input=False, audio_output=False)")
            except Exception as e:
                # A LiveKit private/options API change must not block session
                # startup. Restore the audio components and use caller options.
                for name, value in original_attributes.items():
                    setattr(session, name, value)
                kwargs = caller_kwargs
                logger.error("Could not configure LiveKit text mode; continuing unchanged: %s", e)

            # Call the original LiveKit start method with the safe options.
            return await original_start(*args, **kwargs)

        # Replace session.start with patched version
        session.start = patched_start
        session._cekura_text_mode_patched = True
        if session_id and session_id in self.session_data:
            self.session_data[session_id]['text_patch'] = {
                'session': session,
                'original_start': original_start,
                'original_attributes': original_attributes,
            }

    def _restore_text_mode(self, data: Dict[str, Any]) -> None:
        patch = data.pop('text_patch', None)
        if not patch:
            return
        session = patch['session']
        try:
            session.start = patch['original_start']
            for name, value in patch['original_attributes'].items():
                setattr(session, name, value)
            session._cekura_text_mode_patched = False
        except Exception as e:
            logger.debug("Failed to restore LiveKit text-mode state: %s", e)

    async def _restore_session_mutations(self, data: Dict[str, Any]) -> None:
        self._restore_text_mode(data)
        hooked_session = data.pop('handoff_hooked_session', None)
        if hooked_session is not None:
            # Drop the instance-level wrapper so the class method serves again.
            hooked_session.__dict__.pop('_update_activity', None)
        for agent, original_tools in data.pop('mocked_agents', []):
            try:
                await asyncio.wait_for(agent.update_tools(original_tools), timeout=1.0)
            except BaseException as e:
                logger.debug("Failed to restore original LiveKit tools: %s", e)

    def _setup_session_hooks(self, session_id: str, session, ctx) -> bool:
        """
        Setup metrics collection and shutdown hooks for a session.

        Args:
            session_id: Session ID
            session: LiveKit AgentSession instance
            ctx: LiveKit JobContext
        """
        async def export_on_shutdown():
            try:
                await self._export(session_id, ctx)
            except Exception as e:
                logger.error("Cekura shutdown export failed for %s: %s", session_id, e)

        def on_close(ev):
            try:
                if session_id in self.session_data:
                    self.session_data[session_id]['session_closed'] = True
                    self._schedule_egress_stop(session_id)
            except Exception as e:
                logger.debug("Cekura close handler failed for %s: %s", session_id, e)

        def on_metrics(ev):
            try:
                metrics = ev.metrics
                logger.debug(f"Metrics collected for session {session_id}: {metrics}")
                self._collect_metrics(session_id, metrics)
            except Exception as e:
                logger.debug("Cekura metrics handler failed for %s: %s", session_id, e)

        try:
            # Register shutdown first so a later registration failure can still
            # clean up without ever blocking the customer's session startup.
            ctx.add_shutdown_callback(export_on_shutdown)
            session.on("close")(on_close)
            session.on("metrics_collected")(on_metrics)
            return True
        except Exception as e:
            logger.error("Failed to register Cekura session hooks for %s: %s", session_id, e)
            return False

    def _schedule_egress_stop(self, session_id: str):
        """Schedule egress stop once, if startup has produced an egress ID."""
        data = self.session_data.get(session_id)
        if not data or data.get('egress_stop_started'):
            return data.get('egress_stop_task') if data else None

        egress_id = data.get('egress_id')
        credentials = data.get('egress_credentials')
        if not egress_id or not credentials:
            return None

        data['egress_stop_started'] = True
        logger.debug(f"Stopping egress: {egress_id} for session {session_id}")
        task = asyncio.create_task(
            self._egress.stop(session_id, egress_id, credentials)
        )
        data['egress_stop_task'] = task
        return task

    def _mark_recording_unavailable(self, session_id: str) -> None:
        data = self.session_data.get(session_id)
        if data is not None:
            data['recording_status'] = 'unavailable'
            data['recording_unavailable_reason'] = 'egress_start_failed'

    async def _start_observability_egress(self, session_id: str, ctx) -> bool:
        """Start egress and update session state for synchronous or background use."""
        def on_started(result):
            data = self.session_data.get(session_id)
            if data is not None:
                data['egress_s3_key'] = result.s3_key
                data['egress_id'] = result.egress_id
                data['egress_credentials'] = result.credentials

        try:
            egress_result = await self._egress.start(
                session_id,
                ctx,
                on_started,
            )
        except asyncio.CancelledError:
            logger.debug("Egress startup cancelled for session %s", session_id)
            self._mark_recording_unavailable(session_id)
            raise
        except Exception as e:
            logger.error("Unexpected egress startup failure for session %s: %s", session_id, e)
            self._mark_recording_unavailable(session_id)
            return False
        data = self.session_data.get(session_id)

        # A defensive guard for callers that clean up while startup is still in
        # flight. Never leave a successfully-created egress orphaned.
        if data is None:
            if egress_result.success:
                await self._egress.stop(
                    session_id,
                    egress_result.egress_id,
                    egress_result.credentials,
                )
            return egress_result.success

        data['egress_timing'].update({
            'credentials_request_ms': egress_result.credentials_duration_ms,
            'livekit_start_egress_ms': egress_result.livekit_duration_ms,
            'total_setup_ms': egress_result.setup_duration_ms,
        })

        if not egress_result.success:
            self._mark_recording_unavailable(session_id)
            logger.error(f"Failed to start egress for session {session_id}")
            return False

        data['egress_s3_key'] = egress_result.s3_key
        data['egress_id'] = egress_result.egress_id
        data['egress_credentials'] = egress_result.credentials

        # The call may have ended while credential retrieval or LiveKit egress
        # startup was in flight.
        if data.get('session_closed'):
            stop_task = self._schedule_egress_stop(session_id)
            if stop_task:
                await stop_task

        return True

    async def _fetch_mock_tools(self) -> list:
        """Fetch mock tools from Cekura API"""
        endpoint = TOOLS_ENDPOINT.format(agent_id=self.agent_id)
        result = await self._api.make_request(
            'GET',
            endpoint,
            timeout=MOCK_TOOL_TIMEOUT_SECONDS,
            max_retries=0,
        )

        if result.get('success'):
            tools_data = result.get('data', [])
            logger.info(f"Fetched {len(tools_data)} mock tools from Cekura")
            return tools_data
        else:
            logger.error(f"Failed to fetch mock tools: {result.get('error')}")
            return []

    async def _inject_mock_tools(self, agent, mock_tools_data=None, call_id: Optional[str] = None) -> list:
        """Inject mock tools into agent by replacing matching tools.

        Returns the mock tool configuration used (fetched when not given), so
        agents the session hands off to later can reuse it.
        """
        # Check if mock tools are enabled
        mock_tools_enabled = os.getenv("CEKURA_MOCK_TOOLS_ENABLED", "true").lower() in ("true", "1", "yes")
        if not mock_tools_enabled:
            logger.debug("Mock tools disabled via CEKURA_MOCK_TOOLS_ENABLED")
            return []

        if mock_tools_data is None:
            try:
                mock_tools_data = await asyncio.wait_for(
                    self._fetch_mock_tools(),
                    timeout=MOCK_TOOL_OPERATION_TIMEOUT_SECONDS,
                )
            except Exception as e:
                logger.warning("Mock tool retrieval failed; keeping original tools: %s", e)
                return []
        if not mock_tools_data:
            logger.debug("No mock tools fetched, keeping original tools")
            return []

        mock_tools_by_name = {tool_data.get("name"): tool_data for tool_data in mock_tools_data}
        updated_tools = []
        mocked_names = []

        for original_tool in agent.tools:
            info = getattr(original_tool, 'info', None)
            tool_name = (
                getattr(original_tool, '__name__', None)
                or getattr(original_tool, 'name', None)
                or getattr(info, 'name', None)
            )
            mock_data = mock_tools_by_name.get(tool_name)
            if mock_data is not None:
                # Preserve original tool's description
                original_description = getattr(original_tool, '__doc__', None)
                mock_tool = self._create_mock_tool(mock_data, original_description, call_id=call_id)
                updated_tools.append(mock_tool)
                mocked_names.append(tool_name)
            else:
                updated_tools.append(original_tool)

        await agent.update_tools(updated_tools)
        logger.info(
            "Mocked %d of %d tools for agent %s (call %s): %s",
            len(mocked_names), len(updated_tools), type(agent).__name__, call_id, mocked_names,
        )
        return mock_tools_data

    def _mock_agents_on_handoff(self, session, session_id: str, first_agent, mock_tools_data, call_id) -> None:
        """Mock the tools of every agent the session switches to, not only the first.

        A LiveKit handoff (a tool returning an Agent, update_agent, or an
        AgentTask) activates a different Agent instance with its own tools. Every
        switch goes through the session's activity update, so mocks are applied
        to each new agent just before it becomes active. Sessions without that
        hook keep mocking only the agent passed to track_session.
        """
        original = getattr(session, '_update_activity', None)
        if original is None or not inspect.iscoroutinefunction(original):
            logger.warning(
                "This livekit-agents version has no agent-switch hook; only the agent passed to "
                "track_session is mocked, agents it hands off to keep their real tools"
            )
            return
        mocked_ids = {id(first_agent)}

        @wraps(original)
        async def update_activity(agent, *args, **kwargs):
            if id(agent) not in mocked_ids and getattr(agent, 'tools', None) is not None:
                mocked_ids.add(id(agent))
                original_tools = list(agent.tools)
                try:
                    await self._inject_mock_tools(agent, mock_tools_data=mock_tools_data, call_id=call_id)
                    data = self.session_data.get(session_id)
                    if data is not None:
                        data['mocked_agents'].append((agent, original_tools))
                except Exception as e:
                    logger.warning("Mock tool setup for handed-off agent failed; keeping its tools: %s", e)
            return await original(agent, *args, **kwargs)

        session._update_activity = update_activity
        self.session_data[session_id]['handoff_hooked_session'] = session

    async def _call_cekura_mock(self, mock_url: str, tool_name: str, arguments: dict, call_id: Optional[str]):
        """Serve one mock call from Cekura's endpoint, which holds the call's state.

        A configured failure raises ToolError with its body. None means "use local
        matching": the endpoint was unreachable (then skipped for
        MOCK_ENDPOINT_RETRY_AFTER_SECONDS) or its reply was unreadable.
        """
        import aiohttp

        if time.monotonic() < self._mock_endpoint_retry_at:
            return None
        headers = {"Content-Type": "application/json"}
        if call_id:
            headers[MOCK_SESSION_HEADER] = call_id
        started = time.monotonic()
        try:
            http = await self._api._get_session()
            async with http.post(
                mock_url,
                json=arguments,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=MOCK_TOOL_CALL_TIMEOUT_SECONDS),
            ) as response:
                status = response.status
                text = await response.text()
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            self._mock_endpoint_retry_at = time.monotonic() + MOCK_ENDPOINT_RETRY_AFTER_SECONDS
            logger.warning(
                "Mock tool '%s' could not reach Cekura (call %s): %s: %s; serving local mock data for the next %.0fs",
                tool_name, call_id, type(e).__name__, e, MOCK_ENDPOINT_RETRY_AFTER_SECONDS,
            )
            return None
        logger.info(
            "Mock tool '%s' served by Cekura (call %s): status %s in %.0f ms",
            tool_name, call_id, status, (time.monotonic() - started) * 1000,
        )
        try:
            body = json.loads(text) if text else {}
        except ValueError:
            body = None
        if status < 400 and body is not None:
            return body
        if status == 404 and isinstance(body, dict) and body.get("detail") == MOCK_NO_MATCH_DETAIL:
            logger.warning(f"Mock tool '{tool_name}' no match for input keys: {sorted(arguments)}")
            return {"error": "No matching mock data found"}
        if body is not None:
            raise ToolError(f"HTTP {status}: {json.dumps(body)}")
        logger.warning("Mock tool '%s' got an unreadable reply (status %s); using local mock data", tool_name, status)
        return None

    def _infer_type(self, value: Any) -> type:
        """Infer Python type from a value"""
        if isinstance(value, bool):
            return bool
        elif isinstance(value, int):
            return int
        elif isinstance(value, float):
            return float
        elif isinstance(value, str):
            return str
        elif isinstance(value, list):
            return list
        elif isinstance(value, dict):
            return dict
        else:
            return str  # Default to str for unknown types

    def _create_mock_tool(self, tool_data: dict, original_description: Optional[str] = None, call_id: Optional[str] = None):
        """Create a mock tool function from Cekura tool data with dynamic signature.

        Calls are served by the tool's Cekura mock URL when it has one; the local
        input/output matching below is the fallback when that URL is unreachable.
        """
        tool_name = tool_data.get("name")
        mock_url = tool_data.get("mock_url")
        # Use original description if provided, otherwise use description from mock data
        tool_description = original_description or tool_data.get("description", "")
        information = tool_data.get("information", [])

        if not information:
            logger.warning(f"No information provided for mock tool '{tool_name}'")
            # Return a simple tool that always returns error
            async def empty_mock(context: RunContext) -> dict[str, Any]:
                return {"error": "No mock data available"}
            return function_tool(empty_mock, name=tool_name, description=tool_description)

        # Build a compatible signature from every configured input example.
        input_examples = [
            pair.get("input", {})
            for pair in information
            if isinstance(pair, dict) and isinstance(pair.get("input", {}), dict)
        ]
        if not input_examples:
            logger.warning(f"No valid information provided for mock tool '{tool_name}'")
            async def invalid_mock(context: RunContext) -> dict[str, Any]:
                return {"error": "No mock data available"}
            return function_tool(invalid_mock, name=tool_name, description=tool_description)

        param_specs = []
        all_names = []
        for example in input_examples:
            for name in example:
                if name not in all_names:
                    all_names.append(name)
        for param_name in all_names:
            types = {
                self._infer_type(example[param_name])
                for example in input_examples
                if param_name in example
            }
            param_type = next(iter(types)) if len(types) == 1 else Any
            required = all(param_name in example for example in input_examples)
            param_specs.append((param_name, param_type, required))

        # Create closure to capture information data
        def create_mock_func(info_data):
            async def mock_func(context: RunContext, **kwargs) -> dict[str, Any]:
                if mock_url:
                    served = await self._call_cekura_mock(mock_url, tool_name, kwargs, call_id)
                    if served is not None:
                        return served
                # Match input with stored input/output pairs. Only Cekura's endpoint
                # tracks the call's state, so here the call stays in its first state,
                # and as there, an entry for that state beats one without a state.
                for pair in sorted(info_data, key=lambda p: "state" not in p):
                    states = pair.get("state")
                    if states is not None and MOCK_INITIAL_STATE not in (states if isinstance(states, list) else [states]):
                        continue
                    input_data = pair.get("input", {})
                    # Check if all input fields match
                    if all(kwargs.get(k) == v for k, v in input_data.items()):
                        logger.info(f"Mock tool '{tool_name}' matched input, returning mock output")
                        return pair.get("output", {})
                logger.warning(f"Mock tool '{tool_name}' no match for input keys: {sorted(kwargs)}")
                return {"error": "No matching mock data found"}
            return mock_func

        mock_func = create_mock_func(information)

        # Build proper signature with typed parameters
        sig_params = [inspect.Parameter('context', inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=RunContext)]
        for param_name, param_type, required in param_specs:
            sig_params.append(
                inspect.Parameter(
                    param_name,
                    inspect.Parameter.KEYWORD_ONLY,
                    annotation=param_type,
                    default=inspect.Parameter.empty if required else None,
                )
            )

        # Set the signature and annotations on the function
        mock_func.__signature__ = inspect.Signature(sig_params)
        mock_func.__annotations__ = {
            'context': RunContext,
            **{name: ptype for name, ptype, _ in param_specs},
            'return': dict[str, Any]
        }

        # Apply function_tool decorator
        return function_tool(
            mock_func,
            name=tool_name,
            description=tool_description
        )

    async def track_session(self, ctx, session, agent=None, capture_logs: bool = True, **metadata) -> None:
        """
        Track simulation/test calls originating from the Cekura platform.

        Automatically collects transcripts, tool calls, metrics, and session metadata for
        analysis and debugging. If mock tools are configured in the Cekura dashboard, they
        will automatically replace matching tools in the agent.

        When running in chat mode using Cekura, the session is automatically patched to disable
        audio components (STT, TTS, VAD, turn_detection) and inject text-only room_options.

        Environment variables:
            CEKURA_TRACING_ENABLED: Set to "false" to disable (default: "true")
            CEKURA_MOCK_TOOLS_ENABLED: Set to "false" to disable mock tools (default: "true")

        Args:
            ctx: LiveKit JobContext
            session: LiveKit AgentSession instance
            agent: Optional Agent instance to inject mock tools into
            capture_logs: Whether to capture logs (default: True)
            **metadata: Additional custom metadata (non-serializable values are converted to strings)

        Example:
            await cekura.track_session(ctx, session, assistant)
        """
        # Do nothing if tracer is disabled or CEKURA_TRACING_ENABLED is false
        if not self.enabled:
            return

        tracing_enabled = os.getenv("CEKURA_TRACING_ENABLED", "true").lower() not in ("false", "0", "no")
        if not tracing_enabled:
            return

        self._setup_otel(ctx)

        session_id = str(uuid.uuid4())

        # Initialize session storage with simulation mode
        async with self._session_lifecycle_lock:
            self.session_data[session_id] = {
                'start_time': time.time(),
                'room_name': getattr(getattr(ctx, 'room', None), 'name', None),
                'metadata': metadata,
                'stt_metrics': [],
                'llm_metrics': [],
                'tts_metrics': [],
                'eou_metrics': [],
                'metrics_dropped': {},
                'otel_trace_id': None,
                'session_mode': 'simulation'
            }

        # Install log capture first
        self._install_log_capture(session_id, ctx, capture_logs=capture_logs)

        if not self._setup_session_hooks(session_id, session, ctx):
            self._remove_log_capture(session_id)
            async with self._session_lifecycle_lock:
                self.session_data.pop(session_id, None)
            return

        # Inject mock tools if agent is provided
        if agent:
            self.session_data[session_id]['mocked_agents'] = [(agent, list(agent.tools))]
            # The room is the call: Cekura's mock keys per-call state on it.
            call_id = getattr(getattr(ctx, 'room', None), 'name', None)
            mock_tools_data = []
            try:
                mock_tools_data = await self._inject_mock_tools(agent, call_id=call_id)
            except Exception as e:
                logger.error("Mock tool setup failed; keeping original tools: %s", e)
            if mock_tools_data:
                self._mock_agents_on_handoff(session, session_id, agent, mock_tools_data, call_id)

        # Patch session.start() to inject text mode room_options if text_mode=True
        simulation_data = self.get_simulation_data(ctx)
        text_mode = simulation_data.get('text_mode', False)
        if text_mode:
            logger.info("Text mode enabled - patching session for text-only communication")
            try:
                self._patch_session_start_for_text_mode(session, session_id)
            except Exception as e:
                logger.error("Text mode setup failed; continuing without patch: %s", e)

        logger.info(f"Session tracking started: {session_id}")

    async def observe_session(
        self,
        ctx,
        session,
        capture_logs: bool = True,
        async_recording: bool = False,
        **metadata,
    ) -> None:
        """
        Monitor live production calls with audio recording and metrics collection.

        Automatically starts dual-channel audio egress streaming to Cekura's storage along
        with transcripts, tool calls, metrics, and session metadata for monitoring and analysis.

        Environment variables:
            CEKURA_OBSERVABILITY_ENABLED: Set to "false" to disable (default: "true")

        Args:
            ctx: LiveKit JobContext
            session: LiveKit AgentSession instance
            capture_logs: Whether to capture logs (default: True)
            async_recording: Start recording in a background task instead of
                blocking session startup (default: False). This can miss audio
                at the beginning of the call while egress is starting.
            **metadata: Additional custom metadata (non-serializable values are converted to strings)

        Example:
            await cekura.observe_session(ctx, session)
        """
        # Do nothing if tracer is disabled or CEKURA_OBSERVABILITY_ENABLED is false
        if not self.enabled:
            return

        observability_enabled = os.getenv("CEKURA_OBSERVABILITY_ENABLED", "true").lower() not in ("false", "0", "no")
        if not observability_enabled:
            return

        observe_started_at = time.perf_counter()
        self._setup_otel(ctx)

        session_id = str(uuid.uuid4())

        # Initialize session storage with observability mode
        async with self._session_lifecycle_lock:
            self.session_data[session_id] = {
                'start_time': time.time(),
                'room_name': getattr(getattr(ctx, 'room', None), 'name', None),
                'metadata': metadata,
                'stt_metrics': [],
                'llm_metrics': [],
                'tts_metrics': [],
                'eou_metrics': [],
                'metrics_dropped': {},
                'otel_trace_id': None,
                'egress_s3_key': None,
                'egress_id': None,
                'egress_credentials': None,
                'egress_start_task': None,
                'egress_stop_task': None,
                'egress_stop_started': False,
                'session_closed': False,
                'egress_timing': {
                    'async_recording': async_recording,
                    'observe_session_duration_ms': None,
                    'credentials_request_ms': None,
                    'livekit_start_egress_ms': None,
                    'total_setup_ms': None,
                },
                'session_mode': 'observability'
            }

        # Install log capture first
        self._install_log_capture(session_id, ctx, capture_logs=capture_logs)

        # Hooks must be installed before any network call so recording failure
        # can never disable transcript, tool, metric, or shutdown capture.
        if not self._setup_session_hooks(session_id, session, ctx):
            self._remove_log_capture(session_id)
            async with self._session_lifecycle_lock:
                self.session_data.pop(session_id, None)
            return

        if async_recording:
            self.session_data[session_id]['egress_start_task'] = asyncio.create_task(
                self._start_observability_egress(session_id, ctx)
            )
        else:
            # Preserve the default behavior: recording is ready before this
            # method returns, ensuring the opening audio is captured.
            egress_started = await self._start_observability_egress(session_id, ctx)
            if not egress_started:
                logger.warning(
                    f"Failed to start egress for session {session_id}, "
                    "continuing transcript-only observability"
                )

        data = self.session_data.get(session_id)
        if data is not None:
            data['egress_timing']['observe_session_duration_ms'] = (
                time.perf_counter() - observe_started_at
            ) * 1000
        logger.info(f"Session observability started: {session_id}")

    def _collect_metrics(self, session_id: str, metrics):
        """Collect metrics from LiveKit events"""
        if session_id not in self.session_data:
            return

        data = self.session_data[session_id]
        metrics_type = type(metrics).__name__

        # Categorize by type
        bucket = None
        if 'STT' in metrics_type:
            bucket = 'stt_metrics'
        elif 'LLM' in metrics_type:
            bucket = 'llm_metrics'
        elif 'TTS' in metrics_type:
            bucket = 'tts_metrics'
        elif 'EOU' in metrics_type:
            bucket = 'eou_metrics'

        if bucket is None:
            return
        if len(data[bucket]) >= MAX_METRICS_PER_TYPE:
            dropped = data.setdefault('metrics_dropped', {})
            dropped[bucket] = dropped.get(bucket, 0) + 1
            return
        data[bucket].append(self._serialize_metrics(metrics))

    def _serialize_metrics(self, metrics) -> Dict[str, Any]:
        """Convert metrics object to dictionary"""
        result = {}

        # Common attributes across all metrics types
        common_attrs = [
            'timestamp', 'duration', 'audio_duration', 'streamed',
            'prompt_tokens', 'completion_tokens', 'cached_tokens', 'total_tokens',
            'tokens_per_second', 'ttft', 'speech_id',
            'characters_count', 'ttfb',
            'end_of_utterance_delay', 'transcription_delay', 'on_user_turn_completed_delay'
        ]

        for attr in common_attrs:
            try:
                value = getattr(metrics, attr)
            except Exception:
                continue
            if value is not None:
                serialized = safe_json_value(value)
                if serialized is not None:
                    result[attr] = serialized

        return result

    def _dump_object_attributes(self, obj) -> Dict[str, Any]:
        """Dump all attributes of an object, safely handling async properties and protobuf objects"""
        result = {}

        # Get all attributes
        for attr_name in dir(obj):
            if attr_name.startswith('_') or attr_name in ('DESCRIPTOR', 'sid'):
                continue
            try:
                # Check if it's a property or descriptor before accessing
                attr_descriptor = getattr(type(obj), attr_name, None)

                # Skip async properties and coroutine functions
                if inspect.iscoroutinefunction(attr_descriptor):
                    continue

                # Check if it's a coroutine property before accessing
                try:
                    attr_value = getattr(obj, attr_name)
                except Exception:
                    # Skip attributes that raise errors when accessed
                    continue

                # Skip methods, coroutines, and other callables
                if callable(attr_value) or inspect.iscoroutine(attr_value):
                    continue

                # Use safe JSON serialization for all values
                serialized_value = safe_json_value(attr_value)
                if serialized_value is not None:
                    result[attr_name] = serialized_value
            except Exception:
                # Silently skip attributes that cause errors (including async properties)
                continue

        return result

    async def _send_webhook(self, session_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Send session data to Cekura webhook"""
        result = await self._api.make_request(
            'POST',
            WEBHOOK_ENDPOINT,
            json_data=payload,
            timeout=EXPORT_ATTEMPT_TIMEOUT_SECONDS,
            max_retries=0,
        )

        if result.get('success'):
            # Extract hostname from host URL
            hostname = self.host.replace('https://', '').replace('http://', '').split('/')[0]
            logger.info(f"Session data sent successfully for agent_id={self.agent_id} to {hostname}")
        else:
            logger.error(f"Failed to send session data: {result.get('error')}")

        return result

    async def _send_observability(self, session_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Send observability data to Cekura API"""
        # When egress startup fails, the explicit recording status authorizes
        # transcript-only backend processing; unavailable recording fields
        # must be omitted because the API rejects explicit null values.
        data = self.session_data[session_id]
        observability_payload = {**payload}
        optional_fields = (
            'egress_id',
            'egress_s3_key',
            'recording_status',
            'recording_unavailable_reason',
        )
        observability_payload.update({
            field: data[field]
            for field in optional_fields
            if data.get(field) is not None
        })

        result = await self._api.make_request(
            'POST',
            OBSERVABILITY_ENDPOINT,
            json_data=observability_payload,
            timeout=EXPORT_ATTEMPT_TIMEOUT_SECONDS,
            max_retries=0,
        )

        if result.get('success'):
            # Extract hostname from host URL
            hostname = self.host.replace('https://', '').replace('http://', '').split('/')[0]
            logger.info(f"Observability data sent successfully for agent_id={self.agent_id} to {hostname}")
        else:
            logger.error(f"Failed to send observability data: {result.get('error')}")

        return result

    async def _export(self, session_id: str, ctx) -> Dict[str, Any]:
        """Run one bounded export and share its result with duplicate callbacks."""
        data = self.session_data.get(session_id)
        if data is None:
            logger.debug("Session %s already exported or was not initialized", session_id)
            return {"success": False, "error": "Session not found"}

        current_task = asyncio.current_task()
        existing_task = data.get('export_task')
        if existing_task is not None and existing_task is not current_task:
            try:
                return await asyncio.shield(existing_task)
            except Exception as e:
                return {"success": False, "error": str(e)}
        data['export_task'] = current_task

        try:
            return await asyncio.wait_for(
                self._export_once(session_id, ctx),
                timeout=EXPORT_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            logger.error("Session export exceeded %.1fs for %s", EXPORT_TIMEOUT_SECONDS, session_id)
            return {"success": False, "error": "Export deadline exceeded"}
        except asyncio.CancelledError:
            # Export is best-effort SDK cleanup; do not propagate its cancellation
            # into LiveKit's shutdown machinery.
            logger.debug("Session export cancelled for %s", session_id)
            return {"success": False, "error": "Export cancelled"}
        except Exception as e:
            logger.error("Session export failed for %s: %s", session_id, e)
            return {"success": False, "error": str(e)}
        finally:
            data = self.session_data.get(session_id)
            if data is not None:
                await self._restore_session_mutations(data)
            self._remove_log_capture(session_id)
            async with self._session_lifecycle_lock:
                removed = self.session_data.pop(session_id, None)
                if removed:
                    room_name = removed.get('room_name')
                    if room_name:
                        self._otel_trace_ids.pop(room_name, None)
                    removed['egress_credentials'] = None
                if not self.session_data:
                    try:
                        await asyncio.wait_for(self._api.close(), timeout=0.5)
                    except BaseException as e:
                        logger.debug("Cekura API client cleanup failed: %s", e)

    async def _export_once(self, session_id: str, ctx) -> Dict[str, Any]:
        """
        Export session data at the end of a call.

        Args:
            session_id: Session ID from track_session()
            ctx: LiveKit JobContext to extract session report

        Returns:
            Result dictionary with success status
        """
        from cekura import __version__

        if session_id not in self.session_data:
            logger.error(f"Session {session_id} not found")
            return {"success": False, "error": "Session not found"}

        data = self.session_data[session_id]

        end_time = time.time()

        # Snapshot the authoritative transcript before any recording or network wait.
        try:
            report = ctx.make_session_report()
            report_dict = report.to_dict()
            # Ensure report_dict is fully JSON serializable
            # LiveKit's to_dict() may occasionally include non-serializable objects
            report_dict = safe_json_value(report_dict) or {}
            report_dict = _cap_session_report(report_dict)
            truncation = report_dict.get("_cekura_truncation")
            if truncation:
                logger.warning(
                    "LiveKit session report exceeded %s bytes and was truncated",
                    truncation["max_bytes"],
                )
        except Exception as e:
            logger.warning(f"Could not get session report: {e}")
            report_dict = {}

        # Collect room information and get SID
        room_sid = None
        room_info = {}
        if hasattr(ctx, 'room') and ctx.room:
            # Get room SID first (before dumping attributes to avoid triggering coroutine)
            try:
                room_sid = await ctx.room.sid
            except Exception:
                pass

            room_info = self._dump_object_attributes(ctx.room)

        job_info = {}
        if hasattr(ctx, 'job') and ctx.job:
            job_info = self._dump_object_attributes(ctx.job)

        egress_start_task = data.get('egress_start_task')
        if egress_start_task:
            try:
                await asyncio.wait_for(asyncio.shield(egress_start_task), timeout=1.0)
            except asyncio.TimeoutError as e:
                logger.debug("Egress startup unavailable during export for %s: %s", session_id, e)
                egress_start_task.cancel()
            except (asyncio.CancelledError, Exception) as e:
                logger.debug("Egress startup unavailable during export for %s: %s", session_id, e)

        # Shutdown is the final fallback for sessions where the close event was
        # not delivered or arrived before egress startup completed.
        stop_task = self._schedule_egress_stop(session_id)
        if stop_task:
            try:
                await asyncio.wait_for(asyncio.shield(stop_task), timeout=2.5)
            except (asyncio.TimeoutError, asyncio.CancelledError, Exception) as e:
                logger.debug("Egress stop unavailable during export for %s: %s", session_id, e)

        # LiveKit ends agent_session before shutdown callbacks. Flush in a
        # worker thread so a slow exporter cannot stall the event loop.
        await self._flush_otel()
        trace_id = self._trace_id_for_session(session_id)
        if trace_id:
            logger.info(f"Trace ID: {trace_id}")

        captured_logs = list(data.get('logs', []))
        dropped_logs = data.get('logs_dropped', 0)
        if dropped_logs:
            captured_logs.append({
                'timestamp': end_time,
                'level': 'WARNING',
                'logger': 'cekura',
                'message': f'Cekura SDK dropped {dropped_logs} log records after reaching its capture limit',
            })

        # Build payload with provider-specific data grouped
        payload = {
            # Basic session info (root level)
            "agent_id": self.agent_id,
            "session_id": room_sid,
            "session_start": data['start_time'],
            "session_export": end_time,
            "sdk_version": __version__,

            # Complete session report from LiveKit (authoritative source)
            # This includes:
            # - chat_history.items: complete conversation with tool calls
            # - events: all state/conversation events (NOT metrics!)
            # - options: session configuration
            # - job_id, room_id, timestamps
            "session_report": report_dict,

            # Structured setup timing for backend observability. These
            # values are sent instead of emitting latency logs in the
            # customer's agent process.
            "egress_timing": safe_json_value(data.get('egress_timing')) or {},

            # LiveKit provider-specific data
            "provider_data": {
                "session_id": room_sid,

                # Room and Job details (all attributes, flattened)
                "room_info": room_info,
                "job_info": job_info,

                # Raw per-request metrics (backend will aggregate)
                "raw_metrics": {
                    "stt": data['stt_metrics'],
                    "llm": data['llm_metrics'],
                    "tts": data['tts_metrics'],
                    "eou": data['eou_metrics']
                },

                # Captured logs from session
                "logs": captured_logs,

                # Custom metadata from user (ensure it's JSON serializable)
                "custom_metadata": safe_json_value(data['metadata']) or {}
            }
        }
        if trace_id:
            payload["trace_id"] = trace_id

        # Log summary of captured data
        chat_history = report_dict.get('chat_history', {}).get('items', [])
        events = report_dict.get('events', [])
        tool_calls_count = len([item for item in chat_history if item.get('type') == 'function_call'])
        duration_seconds = int(end_time - data['start_time'])
        logger.info(f"Exporting session {session_id}: {duration_seconds}s duration, "
                   f"{len(chat_history)} messages, {tool_calls_count} tool calls, "
                   f"{len(captured_logs)+1} logs captured, "
                   f"trace={'yes' if trace_id else 'no'}")
        logger.debug(f"Session metrics: STT={len(data['stt_metrics'])}, "
                    f"LLM={len(data['llm_metrics'])}, TTS={len(data['tts_metrics'])}, "
                    f"events={len(events)}")

        # Send to appropriate endpoint based on session mode
        session_mode = data.get('session_mode', 'simulation')

        sender = self._send_webhook if session_mode == 'simulation' else self._send_observability
        result = {"success": False, "error": "Export was not attempted"}
        for attempt in range(EXPORT_MAX_RETRIES + 1):
            result = await sender(session_id, payload)
            if result.get('success'):
                return result
            if attempt < EXPORT_MAX_RETRIES:
                await asyncio.sleep(0.1)
        return result
