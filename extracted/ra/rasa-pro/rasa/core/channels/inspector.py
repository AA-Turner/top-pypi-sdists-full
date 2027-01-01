from __future__ import annotations

import asyncio
import audioop
import base64
import json
import os
import uuid
from functools import partial
from typing import (
    TYPE_CHECKING,
    Any,
    Awaitable,
    Callable,
    ClassVar,
    Dict,
    List,
    Optional,
    Set,
    Text,
    Union,
)

import structlog
from pydantic import BaseModel

from rasa.api.channels._tracker_store_outage import (
    TRACKER_STORE_UNAVAILABLE_ERROR_CODE,
    TrackerStoreOutageRecorder,
)
from rasa.api.channels.v1.socketio import ERROR_EVENT
from rasa.api.tracker._storage_context import without_identity_guard
from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.core._tracker_store_outage import tracker_store_outage_in
from rasa.core.channels import RuntimeAgent, UserMessage
from rasa.core.channels.constants import INSPECTOR_SOCKETIO_PATH
from rasa.core.channels.inspector_spans import (
    SPANS_KEY,
    InspectorSpanFeed,
    tracker_as_dump,
)
from rasa.core.channels.socketio import SocketBlueprint, SocketIOInput, SocketIOOutput
from rasa.core.channels.voice_ready.utils import CallParameters
from rasa.core.channels.voice_stream.audio_bytes import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    RasaAudioBytes,
)
from rasa.core.channels.voice_stream.browser_audio import LatencyOutput
from rasa.core.channels.voice_stream.call_state import call_state
from rasa.core.channels.voice_stream.util import (
    SPEECH_MODEL_CREDENTIAL_KEYS,
    repack_voice_credentials,
)
from rasa.core.channels.voice_stream.voice_channel import (
    ContinueConversationAction,
    DTMFInputAction,
    MarkerInput,
    MarkerMessageOutput,
    NewAudioAction,
    PlaybackMarkerAckAction,
    VoiceChannelAction,
    VoiceInputChannel,
    VoiceMediaMode,
    VoiceOutputChannel,
)
from rasa.core.exceptions import AgentNotReady
from rasa.core.voice.event_composition.events.constants import (
    RESPONSE_EVENT_ID_METADATA_KEY,
)
from rasa.core.voice.event_composition.events.input_events import MarkerType
from rasa.hooks import hookimpl
from rasa.plugin import plugin_manager
from rasa.shared.constants import INSPECTOR_SAMPLE_RATE_ENV_VAR
from rasa.shared.core.constants import ACTION_LISTEN_NAME
from rasa.shared.core.events import ActionExecuted, BotUttered

if TYPE_CHECKING:
    from sanic import Sanic, Websocket  # type: ignore[attr-defined]
    from socketio import AsyncServer

    from rasa.core.agent import Agent
    from rasa.core.channels.conversation_queue.queue import ConversationQueue
    from rasa.core.processor import MessageProcessor
    from rasa.core.voice.event_composition.events.input_events import (
        VoiceInputEvent,
    )
    from rasa.shared.core.trackers import DialogueStateTracker


structlogger = structlog.get_logger()

DEFAULT_SAMPLE_RATE = 48000
SPAN_SOCKET_EVENT = "span"
# Sent after the final tracker push of each engine turn. Not a tracker event:
# the Inspector needs to know when a turn ended, the conversation does not.
TURN_ENDED_SOCKET_EVENT = "turn_ended"
# Sent by the browser when the user hangs up a voice call, before it
# disconnects. A disconnect alone leaves no socket to report an outage to.
VOICE_CALL_END_SOCKET_EVENT = "voice_call_end"
_SAMPLE_RATE_TO_FORMAT = {
    8000: MULAW_8KHZ,
    16000: L16_16KHZ,
    24000: L16_24KHZ,
    48000: L16_48KHZ,
}
_DTMF_KEYPRESS_DIGITS = frozenset("0123456789*#")


def streaming_bot_event(
    accumulated_text: str, response_event_id: Optional[str]
) -> Dict[str, Any]:
    """Build the synthetic bot event that carries streamed text to the Inspector.

    Args:
        accumulated_text: Response text streamed so far.
        response_event_id: Event id of the ``BotUttered`` this text becomes, or
            ``None`` when it is not known while streaming.

    Returns:
        A flat bot event flagged as streaming. It names the committed event in
        its metadata when the id is known, so a client can tell a frame that
        arrives after the commit from a live one.
    """
    metadata: Dict[str, Any] = {"streaming": True}
    if response_event_id is not None:
        metadata[RESPONSE_EVENT_ID_METADATA_KEY] = response_event_id
    return BotUttered(text=accumulated_text, metadata=metadata).as_dict()


def _agent_processor(agent: Optional["Agent"]) -> Optional["MessageProcessor"]:
    """Return the agent's processor, or ``None`` when no agent is wired yet."""
    return agent.processor if agent is not None else None


def does_need_action_prediction(tracker: "DialogueStateTracker") -> bool:
    """Check if the tracker needs an action prediction."""
    return (
        len(tracker.events) == 0
        or not isinstance(tracker.events[-1], ActionExecuted)
        or tracker.events[-1].action_name != ACTION_LISTEN_NAME
    )


class MarkerOutput(BaseModel):
    marker: str
    latency: Optional[LatencyOutput] = None
    offset_ms: Optional[int] = None
    playback_start: Optional[bool] = None

    def serialize_str(self) -> str:
        exclude = set()
        if not self.latency or self.latency.is_empty():
            exclude.add("latency")
        return self.model_dump_json(exclude=exclude, exclude_none=True)


class InspectorTrackerUpdatePlugin:
    """Plugin for publishing tracker updates a socketio channel."""

    def __init__(self, socket_channel: "InspectorInputChannel") -> None:
        self.socket_channel = socket_channel
        self.tasks: List[asyncio.Task] = []

    async def _cancel_tasks(self) -> None:
        """Cancel all remaining tasks."""
        for task in self.tasks:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        self.tasks = []

    def _cleanup_tasks(self) -> None:
        """Remove tasks that have already completed."""
        self.tasks = [task for task in self.tasks if not task.done()]

    @hookimpl
    def after_new_user_message(self, tracker: "DialogueStateTracker") -> None:
        """Triggers a tracker update notification after a new user message."""
        self.handle_tracker_update(tracker)

    @hookimpl
    def after_action_executed(self, tracker: "DialogueStateTracker") -> None:
        """Triggers a tracker update notification after an action is executed."""
        self.handle_tracker_update(tracker)

    @hookimpl
    def after_prediction_loop_end(self, tracker: "DialogueStateTracker") -> None:
        """Publishes the turn's final tracker state, then that the turn ended."""
        self.handle_tracker_update(tracker, turn_ended=True)

    @hookimpl
    def after_response_chunk(
        self,
        tracker: "DialogueStateTracker",
        accumulated_text: str,
        response_event_id: Optional[str],
    ) -> None:
        """Broadcasts tracker updates with streaming response text."""
        task = asyncio.create_task(
            self.socket_channel.publish_streaming_response(
                tracker.sender_id, tracker, accumulated_text, response_event_id
            )
        )
        self.tasks.append(task)
        self._cleanup_tasks()

    def handle_tracker_update(
        self, tracker: "DialogueStateTracker", turn_ended: bool = False
    ) -> None:
        """Handles a tracker update when triggered by a hook.

        Args:
            tracker: The updated tracker.
            turn_ended: Whether the update ends an engine turn. The turn-ended
                message is then sent after the tracker state, in one task, so
                the Inspector always has the turn's events when it hears the
                turn ended.
        """
        structlogger.debug(
            "inspector.after_tracker_update", sender_id=tracker.sender_id
        )
        # directly create a dump to avoid the tracker getting modified by another
        # function before it gets published (since the publishing is scheduled
        # as an async task)
        tracker_dump = tracker_as_dump(
            tracker, _agent_processor(self.socket_channel.agent)
        )
        task = asyncio.create_task(
            self._publish(tracker.sender_id, tracker_dump, turn_ended)
        )
        self.tasks.append(task)
        self._cleanup_tasks()

    async def _publish(
        self, sender_id: str, tracker_dump: Dict[str, Any], turn_ended: bool
    ) -> None:
        await self.socket_channel.publish_tracker_update(sender_id, tracker_dump)
        if turn_ended:
            await self.socket_channel.publish_turn_ended(sender_id)

    @hookimpl
    async def after_server_stop(self) -> None:
        """Cancels all remaining tasks when the server stops."""
        await self._cancel_tasks()


class InspectorInputChannel(SocketIOInput, VoiceInputChannel):
    """Input channel for the communication between Inspector and Rasa Pro."""

    requires_voice_license = False

    @classmethod
    def name(cls) -> Text:
        return "inspector"

    DEFAULT_VOICE_CHANNEL_NAME = "browser_audio"
    DEFAULT_TEXT_CHANNEL_NAME = "custom_text_channel"
    # Used when the channel and agent.yml both omit that side.
    DEFAULT_SPEECH_CONFIG: ClassVar[Dict[str, Dict[str, str]]] = {
        "asr": {"provider": "deepgram"},
        "tts": {"provider": "deepgram"},
    }

    _SOCKETIO_PARAMS: ClassVar[Set[str]] = {
        "user_message_evt",
        "bot_message_evt",
        "namespace",
        "session_persistence",
        "socketio_path",
        "jwt_key",
        "jwt_method",
        "metadata_key",
        "enable_silence_timeout",
    }

    _SOCKETIO_DEFAULTS: ClassVar[Dict[str, Any]] = {
        "user_message_evt": "user_message",
        "bot_message_evt": "bot_message",
        "session_persistence": True,
        "socketio_path": INSPECTOR_SOCKETIO_PATH,
        "jwt_method": "HS256",
        "metadata_key": "metadata",
        "enable_silence_timeout": False,
    }

    def __init__(
        self,
        server_url: str = "localhost",
        asr_config: Optional[Dict[str, Any]] = None,
        tts_config: Optional[Dict[str, Any]] = None,
        voice_channel: Optional[str] = None,
        text_channel: Optional[str] = None,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        span_history_dir: Optional[str] = None,
        span_history_max_age_days: Optional[float] = None,
        **kwargs: Any,
    ) -> None:
        """Creates a `InspectorInputChannel` object.

        Args:
            server_url: Public URL of the server, used by voice sessions.
            asr_config: Speech recognition config (``asr`` in the channel config).
            tts_config: Speech synthesis config (``tts`` in the channel config).
            voice_channel: Output channel name reported for voice sessions.
            text_channel: Output channel name reported for text sessions.
            sample_rate: Voice sample rate; one of 8000, 16000, 24000, 48000.
            span_history_dir: Directory of the span history files when span
                history is kept on disk; defaults to ``.rasa/inspector/spans``
                in the working directory. Whether and where history is kept
                is decided by ``RASA_INSPECTOR_SPAN_HISTORY`` (``off``,
                ``disk`` or ``memory``); unset, it is on disk under
                ``rasa inspect`` and off under ``rasa run``. Only a
                non-empty string is accepted.
            span_history_max_age_days: History files not modified for this
                many days are deleted when the span stream starts. Defaults
                to 7. Only applies on disk.
            **kwargs: Socket.IO options (``user_message_evt``,
                ``bot_message_evt``, ``namespace``, ``session_persistence``,
                ``socketio_path``, ``jwt_key``, ``jwt_method``,
                ``metadata_key``, ``enable_silence_timeout``); the rest are
                voice options passed to ``VoiceInputChannel`` (for example
                ``interruptions_config``, enabled by default).
        """
        self.agent: Optional[Agent] = None
        self.span_feed = InspectorSpanFeed(
            self.publish_span_message, span_history_dir, span_history_max_age_days
        )

        socketio_kwargs = {
            k: v for k, v in kwargs.items() if k in self._SOCKETIO_PARAMS
        }
        for key, default in self._SOCKETIO_DEFAULTS.items():
            socketio_kwargs.setdefault(key, default)

        SocketIOInput.__init__(self, **socketio_kwargs)

        voice_config = {
            key: value
            for key, value in kwargs.items()
            if key not in self._SOCKETIO_PARAMS
        }
        # Only ``enabled`` is filled in. Other omitted keys stay unset so
        # agent.yml can still override them.
        interruptions_config = voice_config.get("interruptions_config")
        if interruptions_config is None:
            voice_config["interruptions_config"] = {"enabled": True}
        elif isinstance(interruptions_config, dict):
            voice_config["interruptions_config"] = {
                "enabled": True,
                **interruptions_config,
            }
        speech_model_config = voice_config.get("speech_model_config")
        media_mode = (
            VoiceMediaMode.SPEECH_MODEL
            if speech_model_config is not None
            else VoiceMediaMode.CASCADED
        )
        if media_mode is VoiceMediaMode.CASCADED:
            if asr_config is None:
                asr_config = dict(self.DEFAULT_SPEECH_CONFIG["asr"])
            if tts_config is None:
                tts_config = dict(self.DEFAULT_SPEECH_CONFIG["tts"])
        else:
            asr_config = {}
            tts_config = {}
        VoiceInputChannel.__init__(
            self,
            server_url=server_url,
            asr_config=asr_config,
            tts_config=tts_config,
            **voice_config,
        )

        self.audio_format = _SAMPLE_RATE_TO_FORMAT[sample_rate]

        self.voice_channel_name = voice_channel or self.DEFAULT_VOICE_CHANNEL_NAME
        self.text_channel_name = text_channel or self.DEFAULT_TEXT_CHANNEL_NAME

        self.active_connections: Dict[str, SocketIOVoiceWebsocketAdapter] = {}
        self.background_tasks: Dict[str, asyncio.Task] = {}
        self._turn_start_times: Dict[Text, float] = {}

        self._register_tracker_update_hook()

    @classmethod
    def from_credentials(
        cls, credentials: Optional[Dict[Text, Any]]
    ) -> "InspectorInputChannel":
        """Creates an InspectorInputChannel from credentials configuration.

        ``null`` values select the defaults.
        """
        if credentials is not None and any(
            key in credentials for key in SPEECH_MODEL_CREDENTIAL_KEYS
        ):
            speech_model_credentials = {**credentials}
            speech_model_credentials.setdefault("server_url", "localhost")
            cls.validate_basic_credentials(speech_model_credentials)
        new_creds = repack_voice_credentials(credentials or {})
        new_creds = {k: v for k, v in new_creds.items() if v is not None}
        env_sample_rate = os.environ.get(INSPECTOR_SAMPLE_RATE_ENV_VAR, "").strip()
        if "sample_rate" not in new_creds and env_sample_rate:
            # Config wins; the env only sets the default.
            try:
                new_creds["sample_rate"] = int(env_sample_rate)
            except ValueError:
                new_creds["sample_rate"] = env_sample_rate
        if (
            new_creds.get("sample_rate") is not None
            and new_creds["sample_rate"] not in _SAMPLE_RATE_TO_FORMAT
        ):
            raise ValueError(
                f"Unsupported sample rate: {new_creds['sample_rate']}. "
                f"Supported rates are: {list(_SAMPLE_RATE_TO_FORMAT.keys())}"
            )
        return cls(**new_creds)

    def get_output_channel(
        self,
    ) -> Optional["InspectorTextOutputChannel"]:
        if self.sio_server is None:
            return None
        return InspectorTextOutputChannel(
            self,
            self.sio_server,
            self.bot_message_evt,
            channel_name=self.text_channel_name,
        )

    async def emit(self, event: str, data: Union[Dict, str], room: str) -> None:
        """Emits an event to the websocket."""
        if not self.sio_server:
            structlogger.error("inspector.emit.sio_not_initialized")
            return
        await self.sio_server.emit(event, data, room=room)

    def _register_tracker_update_hook(self) -> None:
        plugin_manager().register(InspectorTrackerUpdatePlugin(self))

    async def on_tracker_updated(self, tracker: "DialogueStateTracker") -> None:
        """Triggers a tracker update notification after a change to the tracker."""
        await self.publish_tracker_update(
            tracker.sender_id, tracker_as_dump(tracker, _agent_processor(self.agent))
        )

    async def publish_tracker_update(
        self, sender_id: str, tracker_dump: Dict[str, Any]
    ) -> None:
        """Publishes a tracker update notification to the websocket."""
        await self.emit("tracker", tracker_dump, room=sender_id)

    async def publish_turn_ended(self, sender_id: str) -> None:
        """Tell the conversation's room that an engine turn ended."""
        await self.emit(
            TURN_ENDED_SOCKET_EVENT, {"sender_id": sender_id}, room=sender_id
        )

    async def publish_span_message(
        self, conversation_id: str, message: Dict[str, Any]
    ) -> None:
        """Emit one span lifecycle message to the conversation's room."""
        await self.emit(SPAN_SOCKET_EVENT, message, room=conversation_id)

    async def publish_streaming_response(
        self,
        sender_id: str,
        tracker: "DialogueStateTracker",
        accumulated_text: str,
        response_event_id: Optional[str] = None,
    ) -> None:
        """Publishes a streaming response update to the websocket.

        Creates a synthetic tracker state that includes the accumulated
        streaming text as a temporary bot event.

        Args:
            sender_id: Conversation the frame belongs to.
            tracker: Tracker the frame's history is read from.
            accumulated_text: Response text streamed so far.
            response_event_id: Event id of the ``BotUttered`` this text becomes,
                when known. Clients drop the frame once they hold that event.
        """
        state = tracker_as_dump(tracker, _agent_processor(self.agent))
        state["events"] = state.get("events", []) + [
            streaming_bot_event(accumulated_text, response_event_id)
        ]
        await self.emit("tracker", state, room=sender_id)

    async def on_message_proxy(
        self,
        on_new_message: Callable[[UserMessage], Awaitable[Any]],
        message: UserMessage,
    ) -> None:
        """Proxies the on_new_message call to the underlying channel.

        Surfaces an agent-not-ready error to the inspector UI.
        """
        try:
            await on_new_message(message)
        except Exception as e:
            structlogger.exception(
                "inspector.on_new_message.error",
                error=str(e),
                sender_id=message.sender_id,
            )

        if not self.agent or not self.agent.is_ready():
            structlogger.error("inspector.on_message_proxy.agent_not_initialized")
            await self.emit_error(
                "The Rasa Pro model could not be loaded. "
                "Please check the training and deployment logs "
                "for more information.",
                message.sender_id,
                AgentNotReady("The Rasa Pro model could not be loaded."),
            )

    async def emit_error(self, message: str, room: str, e: Exception) -> None:
        await self.emit(
            "error",
            {
                "message": message,
                "error": str(e),
                "exception": str(type(e).__name__),
            },
            room=room,
        )

    async def handle_session_request(
        self, sid: Text, data: Optional[Dict] = None
    ) -> None:
        """Confirm the session and push the conversation it already has.

        The confirm carries the sample rate. A stored conversation is then
        pushed as a ``tracker`` event. When it cannot be read because the
        tracker store is unavailable, a text session gets a ``rasa_error``
        event instead; any other lookup error is only logged.
        """
        import inspect as _inspect

        if data is None:
            data = {}
        if "session_id" not in data or data["session_id"] is None:
            data["session_id"] = uuid.uuid4().hex
        if self.session_persistence:
            if _inspect.iscoroutinefunction(self.sio_server.enter_room):  # type: ignore[union-attr]
                await self.sio_server.enter_room(sid, data["session_id"])  # type: ignore[union-attr]
            else:
                self.sio_server.enter_room(sid, data["session_id"])  # type: ignore[union-attr]
        await self.sio_server.emit(  # type: ignore[union-attr]
            "session_confirm",
            {
                "session_id": data["session_id"],
                "sample_rate": self.audio_format.sample_rate,
            },
            room=sid,
        )
        structlogger.debug(
            "inspector.handle_session_request",
            message=f"User {sid} connected to inspector endpoint.",
            sample_rate=self.audio_format.sample_rate,
        )

        # If a tracker already exists for this session, push it immediately
        # so the inspector can display a previously-saved conversation.
        if self.agent is not None:
            try:
                # Showing a conversation is not continuing it, so a conversation
                # whose events lost their identity is still displayed.
                with without_identity_guard():
                    existing_tracker = await self.agent.tracker_store.retrieve(
                        data["session_id"]
                    )
                if existing_tracker is not None and len(existing_tracker.events) > 0:
                    tracker_dump = tracker_as_dump(
                        existing_tracker, _agent_processor(self.agent)
                    )
                    tracker_dump[SPANS_KEY] = await self.span_feed.history(
                        data["session_id"]
                    )
                    # Push to room=sid (the connecting socket) not room=sender_id.
                    # Only this initial push replays span history; live
                    # updates carry no spans key.
                    # Live updates go to room=sender_id via publish_tracker_update;
                    # with session_persistence=True the client enters that room on
                    # connect so both the initial dump and live events are received.
                    # If session_persistence is disabled the client won't join the
                    # sender_id room and will miss subsequent live tracker events.
                    await self.sio_server.emit(  # type: ignore[union-attr]
                        "tracker", tracker_dump, room=sid
                    )
                    structlogger.debug(
                        "inspector.handle_session_request.pushed_existing_tracker",
                        session_id=data["session_id"],
                    )
            except Exception as exc:
                structlogger.warning(
                    "inspector.handle_session_request.tracker_lookup_failed",
                    session_id=data["session_id"],
                    error=str(exc),
                )
                # Sent after the confirm, which clears an earlier report in the
                # browser. A starting call gets none: the browser reads the
                # report as the end of the call, and the call reports its own
                # outage when it ends.
                if tracker_store_outage_in(exc) is not None and not data.get(
                    "is_voice", False
                ):
                    await self.emit(
                        ERROR_EVENT,
                        {"error": TRACKER_STORE_UNAVAILABLE_ERROR_CODE},
                        room=sid,
                    )

    async def handle_tracker_update(self, sid: str, data: Dict) -> None:
        from rasa.shared.core.trackers import DialogueStateTracker

        structlogger.debug(
            "inspector.sio.handle_tracker_update",
            sid=sid,
            sender_id=data["sender_id"],
        )
        if self.agent is None:
            structlogger.error("inspector.sio.agent_not_initialized")
            return None

        if not (domain := self.agent.domain):
            structlogger.error("inspector.sio.domain_not_initialized")
            return None

        tracker: Optional[DialogueStateTracker] = None

        async with self.agent.lock_store.lock(data["sender_id"]):
            try:
                tracker = DialogueStateTracker.from_dict(
                    data["sender_id"],
                    data["events"],
                    domain.slots,
                    user_id=data.get("user_id"),
                )

                # will override an existing tracker with the same id!
                await self.agent.tracker_store.save(tracker)

                processor = self.agent.processor
                if processor and does_need_action_prediction(tracker):
                    output_channel = self.get_output_channel()

                    try:
                        await processor.run_prediction_loop(output_channel, tracker)
                    except NotImplementedError:
                        # The Mantle engine has no v1 prediction loop, and
                        # its trackers do not end in action_listen — the
                        # replayed events were already saved above, which is
                        # all a v2 tracker update needs.
                        structlogger.debug(
                            "inspector.sio.handle_tracker_update."
                            "prediction_loop_unsupported",
                            sender_id=data["sender_id"],
                        )
                    else:
                        await self.agent.tracker_store.save(tracker)
            except Exception as e:
                structlogger.error(
                    "inspector.sio.handle_tracker_update.error",
                    error=e,
                    sender_id=data["sender_id"],
                )
                await self.emit_error(
                    "An error occurred while updating the conversation.",
                    data["sender_id"],
                    e,
                )

        if not tracker:
            # in case the tracker couldn't be updated, we retrieve the prior
            # version and use that to populate the update. Showing a
            # conversation is not continuing it, so one whose events lost their
            # identity is still displayed.
            with without_identity_guard():
                tracker = await self.agent.tracker_store.get_or_create_tracker(
                    data["sender_id"]
                )
        await self.on_tracker_updated(tracker)

    def channel_bytes_to_rasa_audio_bytes(self, input_bytes: bytes) -> RasaAudioBytes:
        """Voice method to convert channel bytes to RasaAudioBytes."""
        if self.audio_format == MULAW_8KHZ:
            transcoded = audioop.lin2ulaw(input_bytes, 2)
        elif self.audio_format in (L16_16KHZ, L16_24KHZ, L16_48KHZ):
            transcoded = input_bytes
        else:
            raise ValueError(f"Unsupported audio format: {self.audio_format}")
        return RasaAudioBytes(transcoded, format=self.audio_format)

    async def collect_call_parameters(
        self,
        channel_websocket: "Websocket",
        request: Optional[Any] = None,
    ) -> Optional[CallParameters]:
        """Voice method to collect call parameters."""
        session_id = channel_websocket.session_id
        return CallParameters(session_id, "local", "local", stream_id=session_id)

    async def map_input_message(
        self,
        message: Any,
        ws: "Websocket",
    ) -> VoiceChannelAction:
        """Voice method to map websocket messages to actions."""
        if "audio" in message:
            channel_bytes = base64.b64decode(message["audio"])
            audio_bytes = self.channel_bytes_to_rasa_audio_bytes(channel_bytes)
            return NewAudioAction(audio_bytes)
        elif "marker" in message:
            # Forward the client's marker echo to the playback tracking handler.
            marker_message = MarkerOutput.model_validate(message)
            return PlaybackMarkerAckAction(marker_id=marker_message.marker)
        elif "dtmf" in message:
            digit = message["dtmf"]
            if isinstance(digit, str) and digit in _DTMF_KEYPRESS_DIGITS:
                return DTMFInputAction(digit=digit)
        return ContinueConversationAction()

    def _route_voice_message(self, sid: Text, data: Dict[Text, Any]) -> bool:
        if not any(key in data for key in ("audio", "marker", "dtmf")):
            return False

        voice_connection = self.active_connections.get(sid)
        if voice_connection is not None:
            voice_connection.put_message(data)
        return True

    def create_output_channel(
        self, voice_websocket: "Websocket", tts_engine: Optional[TTSEngine]
    ) -> VoiceOutputChannel:
        """Create a voice output channel. This is used by VoiceInputChannel."""
        output_channel = InspectorVoiceOutputChannel(
            voice_websocket=voice_websocket,
            tts_engine=tts_engine,
            tts_cache=self.tts_cache,
            audio_format=self.audio_format,
            channel_name=self.voice_channel_name,
        )
        if isinstance(voice_websocket, SocketIOVoiceWebsocketAdapter):
            voice_websocket.output_channel = output_channel
        return output_channel

    async def interrupt_playback(
        self, ws: Websocket, call_parameters: CallParameters
    ) -> None:
        """Interrupt the current playback of audio."""
        await ws.send(json.dumps({"interruptPlayback": True}))

    def _start_voice_session(
        self,
        session_id: str,
        sid: str,
        agent: RuntimeAgent,
    ) -> None:
        """Create SocketIO WebSocket Adaptor & start async task for voice streaming."""
        if sid in self.active_connections:
            structlogger.warning(
                "inspector._start_voice_session.restarting_existing_session",
                session_id=sid,
            )
            self._cleanup_tasks_for_sid(sid)

        structlogger.info(
            "inspector._start_voice_session.starting_session", session_id=sid
        )

        # Create a websocket adapter for this connection
        ws_adapter = SocketIOVoiceWebsocketAdapter(
            sio_server=self.sio_server,
            session_id=session_id,
            sid=sid,
            bot_message_evt=self.bot_message_evt,
        )
        self.active_connections[sid] = ws_adapter

        # Start voice streaming in an async task
        task = asyncio.create_task(self._handle_voice_streaming(agent, ws_adapter, sid))
        self.background_tasks[sid] = task
        task.add_done_callback(lambda _: self._cleanup_tasks_for_sid(sid))

    async def _handle_voice_streaming(
        self,
        agent: RuntimeAgent,
        ws_adapter: "Websocket",
        sid: str,
    ) -> None:
        """Handle voice streaming for a Socket.IO connection."""
        try:
            try:
                await self.run_audio_streaming(agent, ws_adapter)
            finally:
                # Also for a call that streaming ended with an error.
                await self._report_voice_tracker_store_outage(ws_adapter)
        except Exception as e:
            structlogger.exception(
                "inspector.voice_streaming.error",
                error=str(e),
                sid=sid,
            )
            await self.emit(
                "voice_error",
                {
                    "message": "Voice streaming failed",
                    "error": str(e),
                    "exception": type(e).__name__,
                },
                room=sid,
            )
            if sid in self.active_connections:
                del self.active_connections[sid]

    async def handle_disconnect(
        self,
        input_queue: "ConversationQueue[VoiceInputEvent]",
        call_parameters: CallParameters,
    ) -> None:
        """End the call, and tell the browser first when an outage ended it.

        The call ends even when the report raises.
        """
        try:
            for ws_adapter in list(self.active_connections.values()):
                if ws_adapter.session_id == call_parameters.call_id:
                    await self._report_voice_tracker_store_outage(ws_adapter)
        finally:
            await super().handle_disconnect(input_queue, call_parameters)

    async def handle_voice_call_end(self, sid: str) -> None:
        """End the voice call of a browser that hung up.

        Reports an outage still recorded on the call first, while the browser
        is connected, and then ends the call the way its disconnect does. The
        call ends even when the report raises. A socket without a call is
        ignored.

        Args:
            sid: Socket.IO id of the browser socket that hung up.
        """
        ws_adapter = self.active_connections.get(sid)
        try:
            if ws_adapter is not None:
                await self._report_voice_tracker_store_outage(ws_adapter)
        finally:
            self._cleanup_tasks_for_sid(sid)

    async def _report_voice_tracker_store_outage(self, ws_adapter: "Websocket") -> None:
        """Tell the browser, once, that its call ended on a tracker store outage.

        Only called when the call ends, and only reports an outage that is
        still in effect then. An engine that keeps the call after a failed
        turn clears the record when a later turn succeeds, so a call that
        recovered reports nothing. The record is still set when the call ends
        after repeated failed turns, when the caller hangs up after a turn
        that failed on the store, and when the engine itself ends the call on
        the outage.

        A browser that hangs up says so with ``voice_call_end`` before it
        disconnects, because a report made on the disconnect has no socket
        left to go to.

        A call that ends on an outage cannot publish the tracker update the
        browser reads the session end from, so the browser would keep showing
        an active call. Ending the session waits for the store again, which is
        why the report is not left to the end of streaming alone.
        """
        if not isinstance(ws_adapter, SocketIOVoiceWebsocketAdapter):
            return
        output_channel = ws_adapter.output_channel
        if (
            output_channel is None
            or not output_channel.has_tracker_store_outage
            or ws_adapter.tracker_store_outage_reported
        ):
            return
        ws_adapter.tracker_store_outage_reported = True
        await self.emit(
            ERROR_EVENT,
            {"error": TRACKER_STORE_UNAVAILABLE_ERROR_CODE},
            room=ws_adapter.sid,
        )

    def _cleanup_tasks_for_sid(self, sid: str) -> None:
        if sid in self.background_tasks:
            task = self.background_tasks.pop(sid)
            task.cancel()
        if sid in self.active_connections:
            del self.active_connections[sid]

    @hookimpl
    async def after_server_stop(self) -> None:
        """Cleanup background tasks and active connections when the server stops."""
        structlogger.info("inspector.after_server_stop.cleanup")
        self.span_feed.stop()
        await self.span_feed.drain()
        self.active_connections.clear()
        for task in self.background_tasks.values():
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        self.background_tasks.clear()

    def conversation_blueprint(self, agent: RuntimeAgent) -> SocketBlueprint:
        async def on_new_message(message: UserMessage) -> None:
            await agent.handle_message(message)

        socket_blueprint = super().blueprint(
            partial(self.on_message_proxy, on_new_message)
        )

        if not self.sio_server:
            structlogger.error("inspector.blueprint.sio_not_initialized")
            return socket_blueprint

        @socket_blueprint.listener("after_server_start")  # type: ignore[misc]
        async def after_server_start(
            app: "Sanic", loop: asyncio.AbstractEventLoop
        ) -> None:
            if hasattr(app.ctx, "agent"):
                self.agent = app.ctx.agent
            self.span_feed.start(loop)

        @socket_blueprint.listener("after_server_stop")  # type: ignore[misc]
        async def stop_span_feed(_: "Sanic", __: asyncio.AbstractEventLoop) -> None:
            self.span_feed.stop()
            await self.span_feed.drain()

        @self.sio_server.on("disconnect", namespace=self.namespace)
        async def disconnect(sid: Text) -> None:
            structlogger.debug("inspector.sio.disconnect", sid=sid)
            self._cleanup_tasks_for_sid(sid)

        @self.sio_server.on("session_request", namespace=self.namespace)
        async def session_request(sid: Text, data: Optional[Dict]) -> None:
            """Overrides the base SocketIOInput session_request handler.

            Args:
              sid: ID of the session (from SocketIO).
              data:
                - session_id: Inspector Voice channel is used with a Bridge Architecture
                  (Model Service's Socket Bridge), so we use session_id to remain
                  consistent across the bridge. Session ID becomes the sender_id
                  for the UserMessage.
                - is_voice: Boolean indicating if its a voice session.
            """
            # Call parent session_request handler first
            await self.handle_session_request(sid, data)

            # start a voice session if requested
            if data and data.get("is_voice", False):
                self._start_voice_session(data["session_id"], sid, agent)

        @self.sio_server.on(VOICE_CALL_END_SOCKET_EVENT, namespace=self.namespace)
        async def voice_call_end(sid: Text, data: Optional[Dict] = None) -> None:
            """Handle the ``voice_call_end`` event of a browser that hung up.

            The browser sends it with an empty payload when the user ends a
            voice call, and then keeps its socket open for a short time. The
            answer is a ``rasa_error`` event when the call still had a tracker
            store outage recorded, and nothing otherwise. A browser that only
            disconnects ends its call the same way, without the answer.
            """
            await self.handle_voice_call_end(sid)

        @self.sio_server.on(self.user_message_evt, namespace=self.namespace)
        async def handle_message(sid: Text, data: Dict) -> None:
            """Overrides the base SocketIOInput handle_message handler."""
            if self._route_voice_message(sid, data):
                return

            try:
                # Handle text messages
                await self.handle_user_message(sid, data, on_new_message)
            except Exception as e:
                structlogger.exception(
                    "inspector.sio.handle_message.error",
                    error=str(e),
                    sid=sid,
                )
                await self.emit("error", str(e), room=sid)

        @self.sio_server.on("update_tracker", namespace=self.namespace)
        async def on_update_tracker(sid: Text, data: Dict) -> None:
            await self.handle_tracker_update(sid, data)

        return socket_blueprint


class InspectorTextOutputChannel(SocketIOOutput):
    def __init__(
        self,
        input_channel: "InspectorInputChannel",
        sio_server: AsyncServer,
        bot_message_evt: Text,
        channel_name: str = InspectorInputChannel.DEFAULT_TEXT_CHANNEL_NAME,
    ) -> None:
        super().__init__(input_channel, sio_server, bot_message_evt)
        self._channel_name = channel_name

    def name(self) -> str:  # type: ignore[override]
        return self._channel_name


class InspectorVoiceOutputChannel(TrackerStoreOutageRecorder, VoiceOutputChannel):
    def __init__(
        self,
        voice_websocket: "Websocket",
        tts_engine: TTSEngine,
        tts_cache: Any,
        audio_format: Any,
        channel_name: str = InspectorInputChannel.DEFAULT_VOICE_CHANNEL_NAME,
    ) -> None:
        super().__init__(voice_websocket, tts_engine, tts_cache, audio_format)
        self._channel_name = channel_name

    def name(self) -> str:  # type: ignore[override]
        return self._channel_name

    def rasa_audio_bytes_to_channel_bytes(
        self, rasa_audio_bytes: RasaAudioBytes
    ) -> bytes:
        if self.audio_format == MULAW_8KHZ:
            return audioop.ulaw2lin(rasa_audio_bytes.data, 2)
        elif self.audio_format in (L16_16KHZ, L16_24KHZ, L16_48KHZ):
            return rasa_audio_bytes.data
        else:
            raise ValueError(f"Unsupported audio format: {self.audio_format}")

    def channel_bytes_to_message(self, recipient_id: str, channel_bytes: bytes) -> str:
        return json.dumps({"audio": base64.b64encode(channel_bytes).decode("utf-8")})

    def create_marker_message(self, marker_input: MarkerInput) -> MarkerMessageOutput:
        marker_output = MarkerOutput(
            marker=uuid.uuid4().hex,
            latency=LatencyOutput(
                rasa_processing_latency_ms=call_state.rasa_processing_latency_ms,
                tts_first_byte_latency_ms=call_state.tts_first_byte_latency_ms,
                tts_complete_latency_ms=call_state.tts_complete_latency_ms,
            ),
            offset_ms=(
                marker_input.position.offset_ms
                if marker_input.position is not None
                else None
            ),
            playback_start=(
                True if marker_input.marker_type == MarkerType.START else None
            ),
        )

        return MarkerMessageOutput(
            message_id=marker_output.marker,
            message=marker_output.serialize_str(),
        )


class SocketIOVoiceWebsocketAdapter:
    """Adapter to make Socket.IO work like a Sanic WebSocket for voice channels."""

    def __init__(
        self, sio_server: "AsyncServer", session_id: str, sid: str, bot_message_evt: str
    ) -> None:
        self.sio_server = sio_server
        self.bot_message_evt = bot_message_evt
        self._closed = False
        self._receive_queue: asyncio.Queue[Any] = asyncio.Queue()

        # set once the call has an output channel, to read how the call ended
        self.output_channel: Optional[InspectorVoiceOutputChannel] = None
        self.tracker_store_outage_reported = False

        # the messages need to be emitted on room=sid
        self.sid = sid

        # used by collect_call_parameters
        # ultimately, this becomes the sender_id
        self.session_id = session_id

    @property
    def closed(self) -> bool:
        return self._closed

    async def send(self, data: Any) -> None:
        """Send data to the client."""
        if not self.closed:
            await self.sio_server.emit(self.bot_message_evt, data, room=self.sid)

    async def recv(self) -> Any:
        """Receive data from the client."""
        if self.closed:
            raise ConnectionError("WebSocket is closed")
        return await self._receive_queue.get()

    def put_message(self, message: Any) -> None:
        """Put message in the internal receive queue."""
        self._receive_queue.put_nowait(message)

    async def close(self, code: int = 1000, reason: str = "") -> None:
        """Close the connection."""
        self._closed = True
        # at this point, the client should have disconnected

    def __aiter__(self) -> "SocketIOVoiceWebsocketAdapter":
        """Allow the adapter to be used in an async for loop."""
        return self

    async def __anext__(self) -> Any:
        if self.closed:
            raise StopAsyncIteration
        try:
            message = await self.recv()
            return message
        except Exception:
            raise StopAsyncIteration
