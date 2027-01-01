"""Input channel that runs a voice call over a websocket."""

from __future__ import annotations

import asyncio
import time
from dataclasses import asdict
from typing import (
    TYPE_CHECKING,
    Any,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Set,
    Tuple,
    Union,
)

import aiohttp
import structlog
import websockets.exceptions
from sanic import Websocket  # type: ignore

from rasa.api.channels._runtime import RuntimeAgent
from rasa.api.channels.v1.base import (
    InputChannel,
    OutputChannel,
)
from rasa.api.channels.v1.voice_stream.voice_channel._config import (
    asr_engine_from_config,
    parse_pause_after_filler,
    parse_pause_between_messages,
    resolve_call_silence_timeout,
    tts_engine_from_config,
)
from rasa.api.channels.v1.voice_stream.voice_channel._constants import (
    AGENT_SHUTDOWN_GRACE_PERIOD_SECONDS,
    SPEECH_MODEL_CALL_ID_METADATA_KEY,
)
from rasa.api.channels.v1.voice_stream.voice_channel._plugins.language_change import (
    VoiceLanguageChangePlugin,
)
from rasa.api.channels.v1.voice_stream.voice_channel.output_channel import (
    VoiceOutputChannel,
)
from rasa.api.channels.v1.voice_stream.voice_channel.types import (
    BotPlaybackStartedAction,
    BotPlaybackStoppedAction,
    DTMFInputAction,
    EndConversationAction,
    NewAudioAction,
    PlaybackMarkerAckAction,
    TextInputAction,
    VoiceChannelAction,
    VoiceMediaMode,
)
from rasa.api.voice.asr.v1.exceptions import ASRError
from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.core.channels.conversation_queue.queue import (
    ConversationQueue,
    InMemoryConversationQueue,
)
from rasa.core.channels.voice_ready.utils import (
    CallParameters,
    validate_voice_license_scope,
)
from rasa.core.channels.voice_stream.asr.asr_engine import ASREngine
from rasa.core.channels.voice_stream.asr.asr_event import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
)
from rasa.core.channels.voice_stream.audio_bytes import (
    MULAW_8KHZ,
    RasaAudioBytes,
)
from rasa.core.channels.voice_stream.background_audio import (
    BackgroundAudioPlayer,
    BackgroundAudioSource,
    parse_background_audio_config,
)
from rasa.core.channels.voice_stream.call_recording.recording import (
    CallRecordingSession,
    create_call_recording_session,
)
from rasa.core.channels.voice_stream.call_state import (
    CallState,
    _call_state,
    call_state,
)
from rasa.core.channels.voice_stream.channel_controller.voice_channel_controller import (  # noqa: E501
    VoiceChannelController,
)
from rasa.core.channels.voice_stream.speech_model.factory import (
    speech_model_from_config,
)
from rasa.core.channels.voice_stream.speech_model.output_channel import (
    SpeechModelOutputChannel,
)
from rasa.core.channels.voice_stream.tts.tts_cache import TTSCache
from rasa.core.channels.voice_stream.util import SPEECH_MODEL_CREDENTIAL_KEYS
from rasa.core.voice.backchannel_classifier_loading import backchannel_classifier_loader
from rasa.core.voice.call_config import VoiceCallConfig
from rasa.core.voice.event_composition.events.input_events import (
    BotPlaybackStartedInputEvent,
    BotPlaybackStoppedInputEvent,
    DTMFKeypressInputEvent,
    FinalTranscriptInputEvent,
    LocalPlaybackAudioSentInputEvent,
    PartialTranscriptInputEvent,
    PlaybackMarkerAcknowledgedInputEvent,
    SessionEndedInputEvent,
    SessionStartedInputEvent,
    VoiceInputEvent,
)
from rasa.core.voice.interruptions import (
    parse_interruption_config,
    resolve_interruption_config,
)
from rasa.shared.exceptions import InvalidConfigException
from rasa.shared.utils.common import mark_as_beta_feature
from rasa.tracing import voice as voice_tracing
from rasa.tracing.voice import semconv as voice_semconv
from rasa.tracing.voice_usage import bind_voice_usage_session
from rasa.utils.log_utils import conversation_log_context

if TYPE_CHECKING:
    from rasa.engine.storage.storage import ModelMetadata

logger = structlog.get_logger(__name__)


class VoiceInputChannel(InputChannel):
    # All children of this class require a voice license to be used.
    requires_voice_license = True

    def __init__(
        self,
        server_url: str | None = None,
        asr_config: Optional[Dict[str, Any]] = None,
        tts_config: Optional[Dict[str, Any]] = None,
        interruptions_config: Optional[Dict[str, Any]] = None,
        silence_timeout: Optional[Union[float, int]] = None,
        background_audio: Optional[Dict[str, Any]] = None,
        pause_after_filler: Optional[float] = None,
        pause_between_messages: Optional[float] = None,
        speech_model_config: Optional[Dict[str, Any]] = None,
    ) -> None:
        # Published channels construct with no arguments. ``connect`` copies
        # state from the configured instance built by ``from_credentials``.
        if server_url is None:
            self.asr_config = asr_config or {}
            self.tts_config = tts_config or {}
            self.speech_model_config = speech_model_config
            return

        if self.requires_voice_license:
            validate_voice_license_scope()

        self.audio_format = MULAW_8KHZ
        self.server_url = server_url
        self.media_mode = (
            VoiceMediaMode.SPEECH_MODEL
            if speech_model_config is not None
            else VoiceMediaMode.CASCADED
        )
        if self.media_mode is VoiceMediaMode.SPEECH_MODEL:
            if asr_config is None:
                asr_config = {}
            if tts_config is None:
                tts_config = {}
        self.asr_config = asr_config or {}
        self.tts_config = tts_config or {}
        self.speech_model_config = speech_model_config
        if self.speech_model_config is not None:
            mark_as_beta_feature("Speech Models")
        self.tts_cache = TTSCache(self.tts_config.get("cache_size", 1000))
        self.interruptions_config = (
            parse_interruption_config(interruptions_config, channel_name=self.name())
            if interruptions_config is not None
            else None
        )
        self.silence_timeout: Optional[float] = (
            float(silence_timeout) if silence_timeout is not None else None
        )
        # Register the channel's interruption settings. The loader downloads the
        # model once an agent loads, if a call uses the backchannel classifier.
        backchannel_classifier_loader.register_voice_channel(
            self.interruptions_config, channel_name=self.name()
        )
        background_audio_config = parse_background_audio_config(background_audio)
        self.background_audio_source = (
            BackgroundAudioSource(background_audio_config)
            if background_audio_config
            else None
        )
        self.pause_after_filler = parse_pause_after_filler(pause_after_filler)
        self.pause_between_messages = parse_pause_between_messages(
            pause_between_messages
        )

        logger.info(
            "voice_channel.initialized",
            name=self.name(),
            server_url=self.server_url,
            asr_config=self.asr_config,
            tts_config=self.tts_config,
            media_mode=self.media_mode.value,
            interruptions_config=(
                self.interruptions_config.model_dump()
                if self.interruptions_config is not None
                else None
            ),
            background_audio_config=background_audio_config,
            pause_after_filler=self.pause_after_filler,
            pause_between_messages=self.pause_between_messages,
        )

    def get_sender_id(self, call_parameters: CallParameters) -> str:
        """Get the sender ID for the channel."""
        return call_parameters.call_id

    @classmethod
    def validate_basic_credentials(cls, credentials: Optional[Dict[str, Any]]) -> None:
        """Validate the basic credentials for the voice channel."""
        if not credentials:
            cls.raise_missing_credentials_exception()
        if not isinstance(credentials, dict):
            raise InvalidConfigException(
                "Credentials must be a dictionary for voice channel."
            )

        if "server_url" not in credentials:
            raise InvalidConfigException(
                "Missing required fields in credentials: server_url "
                f"for channel {cls.name()}"
            )

        has_asr = "asr" in credentials
        has_tts = "tts" in credentials
        speech_model_key = next(
            (key for key in SPEECH_MODEL_CREDENTIAL_KEYS if key in credentials),
            None,
        )
        has_speech_model = speech_model_key is not None
        has_cascaded = has_asr and has_tts
        if has_asr != has_tts:
            raise InvalidConfigException(
                "Voice channel credentials must configure both 'asr' and 'tts'."
            )
        for media_key in ("asr", "tts"):
            if media_key in credentials and not isinstance(
                credentials[media_key], dict
            ):
                raise InvalidConfigException(
                    f"Voice channel '{media_key}' credentials must be a dictionary."
                )
        if has_cascaded == has_speech_model:
            raise InvalidConfigException(
                "Voice channel credentials must configure exactly one media mode: "
                "either 'asr' with 'tts', or 'speech_model'."
            )
        media_mode = (
            VoiceMediaMode.SPEECH_MODEL if has_speech_model else VoiceMediaMode.CASCADED
        )
        if media_mode is VoiceMediaMode.SPEECH_MODEL and speech_model_key is not None:
            if not isinstance(credentials[speech_model_key], dict):
                raise InvalidConfigException(
                    "Voice channel 'speech_model' credentials must be a dictionary."
                )
            speech_model_from_config(credentials[speech_model_key], MULAW_8KHZ)

    @classmethod
    def from_credentials(
        cls, credentials: Optional[Dict[str, Any]]
    ) -> VoiceInputChannel:
        raise NotImplementedError

    def channel_bytes_to_rasa_audio_bytes(self, input_bytes: bytes) -> RasaAudioBytes:
        raise NotImplementedError

    async def collect_call_parameters(
        self,
        channel_websocket: Websocket,
        request: Optional[Any] = None,
    ) -> Optional[CallParameters]:
        raise NotImplementedError

    def build_turn_metadata(self, call_parameters: CallParameters) -> Dict[str, Any]:
        """Builds the metadata stamped onto a user turn.

        Every voice turn carries the call parameters collected at connect time
        so custom actions can read them from `tracker.latest_message["metadata"]`.

        Args:
            call_parameters: The call parameters collected when the call began.

        Returns:
            The call parameters as a dict.
        """
        return asdict(call_parameters)

    async def start_session(
        self,
        input_queue: ConversationQueue[VoiceInputEvent],
        call_parameters: CallParameters,
    ) -> None:
        """Start a voice session by enqueuing a SessionStartedInputEvent."""
        metadata = self.build_turn_metadata(call_parameters)
        event = SessionStartedInputEvent(
            metadata=metadata,
        )
        await input_queue.put(event)

    async def map_input_message(
        self,
        message: Any,
        ws: Websocket,
    ) -> VoiceChannelAction:
        """Map a channel input message to a voice channel action."""
        raise NotImplementedError

    async def interrupt_playback(
        self, ws: Websocket, call_parameters: CallParameters
    ) -> None:
        """Interrupt the current playback of audio.

        This function is used for interruption handling.
        As not all channels support flushing bot audio buffer,
        if a channel does not implement it. It has no effect.
        """
        pass

    async def receive_asr_events(
        self,
        asr_engine: ASREngine,
        tts_engine: TTSEngine,
        ws: Websocket,
        call_parameters: CallParameters,
        input_queue: ConversationQueue[VoiceInputEvent],
        agent: Optional[RuntimeAgent] = None,
        sender_id: Optional[str] = None,
    ) -> None:
        """Forward every ASR event from the engine onto the input queue."""
        try:
            async for event in asr_engine.stream_asr_events():
                logger.debug("voice_channel.receive_asr_events", ev=event)
                voice_tracing.trace_asr_event(event, asr_engine)
                await self.handle_asr_event(
                    event,
                    input_queue,
                    call_parameters,
                    asr_metadata=asr_engine.vendor_metadata(),
                )
        except Exception as e:
            logger.error(
                "voice_channel.receive_asr_events.error",
                call_id=call_parameters.call_id,
                error=repr(e),
            )
            # Close the active transcription span as failed before re-raising.
            voice_tracing.get_current_transcribe_audio_recorder().record_error(e).end()
            raise
        finally:
            # Close an unfinished transcription span during stream teardown.
            voice_tracing.get_current_transcribe_audio_recorder().end()

    async def asr_keep_alive_task(self, asr_engine: ASREngine) -> None:
        interval = getattr(asr_engine.config, "keep_alive_interval", 5)
        while True:
            await asyncio.sleep(interval)
            await asr_engine.send_keep_alive()

    def _resolve_call_config(self, agent: RuntimeAgent) -> VoiceCallConfig:
        """Combine this channel's settings with the loaded agent's for one call."""
        resolved = resolve_call_silence_timeout(
            self.silence_timeout, agent.voice_silence_timeout
        )
        return VoiceCallConfig(
            silence_timeout=resolved.timeout,
            silence_timeout_source=resolved.source,
            interruptions=resolve_interruption_config(
                self.interruptions_config, agent.voice_interruptions
            ),
        )

    def _initialize_call_state(
        self,
        model_metadata: Optional["ModelMetadata"],
        call_config: VoiceCallConfig,
    ) -> None:
        call_state_ = CallState(
            silence_timeout=call_config.silence_timeout,
            silence_timeout_source=call_config.silence_timeout_source,
        )
        call_state_.current_language = (
            model_metadata.language
            if model_metadata and model_metadata.language
            else "en"
        )
        _call_state.set(call_state_)

    def _get_asr_and_tts_engines(
        self, model_metadata: Optional["ModelMetadata"]
    ) -> Tuple[ASREngine, TTSEngine]:
        language = (
            model_metadata.language
            if model_metadata and model_metadata.language
            else "en"
        )
        additional_languages = (
            model_metadata.additional_languages if model_metadata else None
        )
        if self.asr_config is None or self.tts_config is None:
            raise InvalidConfigException(
                "ASR and TTS configurations are required for cascaded voice mode."
            )
        asr_engine = asr_engine_from_config(
            asr_config=self.asr_config,
            format=self.audio_format,
            language=language,
            additional_languages=additional_languages,
        )
        tts_engine = tts_engine_from_config(
            tts_config=self.tts_config,
            format=self.audio_format,
            language=language,
            additional_languages=additional_languages,
        )
        return asr_engine, tts_engine

    async def _create_background_audio_player(
        self,
    ) -> Optional[BackgroundAudioPlayer]:
        """Returns this call's background audio player, if one is configured."""
        if self.background_audio_source is None:
            return None
        track = await self.background_audio_source.create_track(
            self.audio_format.sample_rate
        )
        if track is None:
            return None
        return BackgroundAudioPlayer(track, self.audio_format)

    def _call_span_attributes(self, call_config: VoiceCallConfig) -> Dict[str, Any]:
        """Return non-sensitive channel, provider, locale, and barge-in attributes.

        Args:
            call_config: Voice settings configured for this call.
        """
        attributes: Dict[str, Any] = {
            voice_semconv.VOICE_CHANNEL_NAME: self.name(),
            voice_semconv.VOICE_BARGE_IN_ENABLED: call_config.interruptions.enabled,
        }
        if call_config.interruptions.enabled:
            attributes[voice_semconv.VOICE_BARGE_IN_MIN_WORDS] = (
                call_config.interruptions.min_words
            )
            attributes[voice_semconv.VOICE_BARGE_IN_BACKCHANNEL_THRESHOLD] = (
                call_config.interruptions.backchannel_threshold
            )
            attributes[voice_semconv.VOICE_BARGE_IN_BACKCHANNEL_CLASSIFIER] = (
                call_config.interruptions.backchannel_classifier
            )
            cooldown = call_config.interruptions.cooldown
            if cooldown is not None:
                attributes.update(
                    {
                        voice_semconv.VOICE_BARGE_IN_COOLDOWN_MAX_INTERRUPTIONS: (
                            cooldown.max_interruptions
                        ),
                        voice_semconv.VOICE_BARGE_IN_COOLDOWN_WINDOW: cooldown.window,
                        voice_semconv.VOICE_BARGE_IN_COOLDOWN_DURATION: (
                            cooldown.duration
                        ),
                        voice_semconv.VOICE_BARGE_IN_COOLDOWN_SCOPE: (
                            cooldown.scope.value
                        ),
                    }
                )
        if self.asr_config is not None:
            asr_provider = self.asr_config.get("provider") or self.asr_config.get(
                "name"
            )
            if asr_provider:
                attributes[voice_semconv.VOICE_ASR_PROVIDER] = str(asr_provider)
        if self.tts_config is not None:
            tts_provider = self.tts_config.get("provider") or self.tts_config.get(
                "name"
            )
            if tts_provider:
                attributes[voice_semconv.VOICE_TTS_PROVIDER] = str(tts_provider)
        if call_state.current_language:
            attributes[voice_semconv.VOICE_LOCALE] = call_state.current_language
        return attributes

    async def run_audio_streaming(
        self,
        agent: RuntimeAgent,
        channel_websocket: Websocket,
        request: Optional[Any] = None,
    ) -> None:
        """Pipe input audio to ASR and consume ASR events simultaneously."""
        # Call parameters
        model_metadata = agent.model_metadata
        call_config = self._resolve_call_config(agent)
        self._initialize_call_state(model_metadata, call_config)

        call_parameters = await self.collect_call_parameters(channel_websocket, request)
        if call_parameters is None:
            raise ValueError("Failed to extract call parameters for call.")

        sender_id = self.get_sender_id(call_parameters)
        with conversation_log_context(sender_id):
            recording_session = create_call_recording_session(
                config=agent.recording_config,
                conversation_id=sender_id,
                assistant_id=model_metadata.assistant_id if model_metadata else None,
                call_parameters=call_parameters,
                audio_format=self.audio_format,
                event_broker=agent.event_broker,
            )

            # Open the root span for this streaming session.
            with voice_tracing.voice_call_span(
                call_id=call_parameters.call_id,
                conversation_id=sender_id,
                attributes=self._call_span_attributes(call_config),
            ):
                await self._run_audio_streaming_session(
                    agent,
                    channel_websocket,
                    model_metadata,
                    call_parameters,
                    sender_id,
                    call_config,
                    recording_session,
                )

    async def _run_audio_streaming_session(
        self,
        agent: RuntimeAgent,
        channel_websocket: Websocket,
        model_metadata: Optional["ModelMetadata"],
        call_parameters: CallParameters,
        sender_id: str,
        call_config: VoiceCallConfig,
        recording_session: Optional[CallRecordingSession] = None,
    ) -> None:
        """Run the configured voice media mode for one call."""
        with bind_voice_usage_session(sender_id):
            if self.media_mode is VoiceMediaMode.SPEECH_MODEL:
                await self._run_speech_model_streaming(
                    agent,
                    channel_websocket,
                    call_parameters,
                    sender_id,
                    call_config,
                    recording_session,
                )
                return
            if self.media_mode is VoiceMediaMode.CASCADED:
                await self._run_cascaded_streaming(
                    agent,
                    channel_websocket,
                    model_metadata,
                    call_parameters,
                    sender_id,
                    call_config,
                    recording_session,
                )
                return
        raise RuntimeError(f"Unsupported voice media mode: {self.media_mode}")

    async def _run_cascaded_streaming(
        self,
        agent: RuntimeAgent,
        channel_websocket: Websocket,
        model_metadata: Optional["ModelMetadata"],
        call_parameters: CallParameters,
        sender_id: str,
        call_config: VoiceCallConfig,
        recording_session: Optional[CallRecordingSession] = None,
    ) -> None:
        """Run streaming tasks and teardown for one call using ASR and TTS."""
        asr_engine, tts_engine = self._get_asr_and_tts_engines(model_metadata)
        async with asr_engine, tts_engine:
            try:
                # Session plumbing
                input_queue: ConversationQueue[VoiceInputEvent] = (
                    InMemoryConversationQueue[VoiceInputEvent](
                        conversation_id=sender_id,
                        input_channel=self.name(),
                        maxsize=50,
                    )
                )
                logger.info(
                    "voice_channel.input_queue_created",
                    conversation_id=sender_id,
                    call_id=call_parameters.call_id,
                )
                output_channel = self.create_output_channel(
                    channel_websocket, tts_engine
                )
                output_channel.min_delay_after_filler_seconds = self.pause_after_filler
                output_channel.min_delay_between_bot_messages_seconds = (
                    self.pause_between_messages
                )
                output_channel.recording_session = recording_session
                output_channel.input_queue = input_queue
                output_channel.set_interrupt_playback(
                    lambda: self.interrupt_playback(channel_websocket, call_parameters)
                )
                output_channel.background_audio = (
                    await self._create_background_audio_player()
                )
                language_plugin = VoiceLanguageChangePlugin(
                    sender_id, asr_engine, tts_engine
                )

                # Concurrent streaming. `agent_task` is kept separate from
                # `io_tasks` so shutdown can await it (not only cancel it) and
                # let session-end events finish.
                agent_task: Optional[asyncio.Task[Any]] = None
                io_tasks: List[asyncio.Task[Any]] = []

                try:
                    language_plugin.register_hook()
                    if output_channel.background_audio is not None:
                        output_channel.background_audio.start(
                            lambda chunk: (
                                output_channel.send_background_audio_bytes(
                                    sender_id, chunk
                                )
                            ),
                        )

                    channel_controller = VoiceChannelController(
                        input_channel=self,
                        input_queue=input_queue,
                        call_parameters=call_parameters,
                    )

                    # Start the agent conversation handler
                    agent_task = asyncio.create_task(
                        agent.handle_conversation(
                            input_queue,
                            output_channel,
                            channel_controller,
                            call_config=call_config,
                        )
                    )

                    # Send session start event
                    await self.start_session(input_queue, call_parameters)
                    voice_tracing.get_current_call_root_span().record_call_started()

                    io_tasks = [
                        asyncio.create_task(
                            self._consume_audio_bytes(
                                channel_websocket,
                                asr_engine,
                                input_queue,
                                call_parameters,
                                recording_session,
                            ),
                            name="caller_audio",
                        ),
                        asyncio.create_task(
                            self.receive_asr_events(
                                asr_engine,
                                tts_engine,
                                channel_websocket,
                                call_parameters,
                                input_queue,
                                agent,
                                sender_id,
                            ),
                            name="asr_receive",
                        ),
                        asyncio.create_task(
                            self.asr_keep_alive_task(asr_engine),
                            name="asr_keep_alive",
                        ),
                    ]
                    # Include agent_task so a crash in the agent also unblocks
                    # the wait and triggers cleanup.
                    done, _ = await asyncio.wait(
                        [*io_tasks, agent_task],
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    io_task_set = set(io_tasks)
                    for task in done:
                        if task not in io_task_set:
                            continue
                        task_name = task.get_name()
                        exception = None if task.cancelled() else task.exception()
                        if exception is not None:
                            logger.error(
                                "voice_channel.streaming_task_failed",
                                call_id=call_parameters.call_id,
                                task=task_name,
                                exception_type=type(exception).__name__,
                            )
                        elif task_name != "caller_audio" or task.cancelled():
                            logger.warning(
                                "voice_channel.streaming_task_ended_unexpectedly",
                                call_id=call_parameters.call_id,
                                task=task_name,
                            )
                finally:
                    # Marked before the shutdown grace period so the recording
                    # ends at the moment the call dropped, not when the agent
                    # finishes shutting down.
                    if recording_session is not None:
                        recording_session.mark_call_ended()
                    voice_tracing.get_current_call_root_span().record_call_ended()
                    if output_channel.background_audio is not None:
                        await output_channel.background_audio.stop()
                    # Stop I/O before waiting for the agent. Cancelling the read
                    # loop still signals session end so the agent can finish.
                    for task in io_tasks:
                        task.cancel()
                    if io_tasks:
                        await asyncio.gather(*io_tasks, return_exceptions=True)
                        for task in io_tasks:
                            voice_tracing.get_current_call_root_span().check_and_record_task_failure(
                                task
                            )

                    # Give the agent a grace period to finish pending work (e.g.
                    # session end) before the engines are closed. Cancels the
                    # task if it hangs.
                    if agent_task is not None:
                        await self._await_agent_shutdown(agent_task, call_parameters)
                        voice_tracing.get_current_call_root_span().check_and_record_task_failure(
                            agent_task
                        )

                    if isinstance(output_channel, OutputChannel):
                        await output_channel.shutdown_response_deliveries()

                    # Unregister the language-change hook before the surrounding
                    # ``async with`` closes the ASR/TTS connections.
                    await language_plugin.unregister_hook()
            finally:
                await channel_websocket.close()
                if recording_session is not None:
                    await recording_session.finalize()

    async def _run_speech_model_streaming(
        self,
        agent: RuntimeAgent,
        channel_websocket: Websocket,
        call_parameters: CallParameters,
        sender_id: str,
        call_config: VoiceCallConfig,
        recording_session: Optional[CallRecordingSession] = None,
    ) -> None:
        """Run a voice call through one speech model session."""
        if self.speech_model_config is None:
            raise RuntimeError("Speech model configuration is missing.")
        # `transport_output` plays audio to the caller.
        transport_output = self.create_output_channel(channel_websocket, None)
        transport_output.set_interrupt_playback(
            lambda: self.interrupt_playback(channel_websocket, call_parameters)
        )

        async def send_output_audio(audio: RasaAudioBytes) -> None:
            await transport_output.send_audio_bytes(sender_id, audio)
            if transport_output.input_queue is not None:
                await transport_output.input_queue.put(
                    LocalPlaybackAudioSentInputEvent(
                        utterance_id=call_parameters.call_id,
                        duration_seconds=audio.full_seconds(),
                        response_event_id=call_parameters.call_id,
                    )
                )

        speech_model = speech_model_from_config(
            self.speech_model_config,
            self.audio_format,
            output_audio_sender=send_output_audio,
            interrupt_playback=transport_output.interrupt_playback,
        )
        call_ended = False
        try:
            async with speech_model:
                input_queue: ConversationQueue[VoiceInputEvent] = (
                    InMemoryConversationQueue[VoiceInputEvent](
                        conversation_id=sender_id,
                        input_channel=self.name(),
                        maxsize=50,
                    )
                )
                transport_output.input_queue = input_queue
                output_channel = SpeechModelOutputChannel(
                    speech_model=speech_model,
                    input_queue=input_queue,
                    recording_session=recording_session,
                    transport_output=transport_output,
                )
                channel_controller = VoiceChannelController(
                    input_channel=self,
                    input_queue=input_queue,
                    call_parameters=call_parameters,
                )
                agent_task = asyncio.create_task(
                    agent.handle_conversation(
                        input_queue,
                        output_channel,
                        channel_controller,
                        call_config=call_config,
                    )
                )
                io_tasks: List[asyncio.Task[Any]] = []
                background_tasks: Set[asyncio.Task[Any]] = set()

                async def dispatch_background_input(call_id: str, message: str) -> None:
                    async def process_background_input() -> None:
                        async with output_channel.collect_background_response(
                            call_id
                        ) as completion:
                            metadata = {
                                **self.build_turn_metadata(call_parameters),
                                SPEECH_MODEL_CALL_ID_METADATA_KEY: call_id,
                            }
                            await input_queue.put(
                                FinalTranscriptInputEvent(
                                    text=message,
                                    metadata=metadata,
                                )
                            )
                            logger.debug(
                                "voice_channel.speech_model.background_request_sent",
                                provider=speech_model.provider_name,
                                call_id=call_id,
                                request_length=len(message),
                                request=message,
                            )
                            result = await completion
                            await output_channel.send_background_result(call_id, result)

                    task = asyncio.create_task(process_background_input())
                    background_tasks.add(task)
                    task.add_done_callback(
                        lambda completed_task: self._background_task_done(
                            completed_task, background_tasks
                        )
                    )

                try:
                    await self.start_session(input_queue, call_parameters)
                    voice_tracing.get_current_call_root_span().record_call_started()
                    await asyncio.wait_for(
                        output_channel.wait_until_session_ready(), timeout=30.0
                    )
                    io_tasks = [
                        asyncio.create_task(
                            self._consume_audio_bytes(
                                channel_websocket,
                                None,
                                input_queue,
                                call_parameters,
                                recording_session=recording_session,
                                audio_sender=speech_model.send_audio,
                                forward_non_audio_events=False,
                            )
                        ),
                        asyncio.create_task(
                            speech_model.run(dispatch_background_input)
                        ),
                    ]
                    await asyncio.wait(
                        [*io_tasks, agent_task],
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                finally:
                    if recording_session is not None:
                        recording_session.mark_call_ended()
                    voice_tracing.get_current_call_root_span().record_call_ended()
                    call_ended = True
                    for task in [*io_tasks, *background_tasks]:
                        task.cancel()
                    if io_tasks or background_tasks:
                        await asyncio.gather(
                            *io_tasks, *background_tasks, return_exceptions=True
                        )
                    for task in io_tasks:
                        voice_tracing.get_current_call_root_span().check_and_record_task_failure(
                            task
                        )
                    await self._await_agent_shutdown(agent_task, call_parameters)
                    voice_tracing.get_current_call_root_span().check_and_record_task_failure(
                        agent_task
                    )
                    await output_channel.shutdown_response_deliveries()
        finally:
            try:
                if recording_session is not None:
                    if not call_ended:
                        recording_session.mark_call_ended()
                    await recording_session.finalize()
            finally:
                # Still end the call if this task is cancelled during finalize.
                if not call_ended:
                    voice_tracing.get_current_call_root_span().record_call_ended()
                await channel_websocket.close()

    @staticmethod
    def _background_task_done(
        task: asyncio.Task[Any], background_tasks: Set[asyncio.Task[Any]]
    ) -> None:
        """Release a completed delegation task and report provider failures."""
        background_tasks.discard(task)
        if task.cancelled():
            return
        error = task.exception()
        if error is not None:
            logger.error(
                "voice_channel.speech_model.background_task_failed",
                error_type=type(error).__name__,
            )

    async def _consume_audio_bytes(
        self,
        channel_websocket: Websocket,
        asr_engine: Optional[ASREngine],
        input_queue: ConversationQueue[VoiceInputEvent],
        call_parameters: CallParameters,
        recording_session: Optional[CallRecordingSession] = None,
        audio_sender: Optional[Callable[[RasaAudioBytes], Awaitable[None]]] = None,
        forward_non_audio_events: bool = True,
    ) -> None:
        """Read websocket frames and route audio to a media engine or the queue.

        Always enqueue a SessionEndedInputEvent when input ends or teardown
        cancels the task. Cancellation does not record a remote disconnect.
        """
        if audio_sender is None:
            if asr_engine is None:
                raise ValueError("An ASR engine or audio sender is required.")
            audio_sender = asr_engine.send_audio_chunks
        is_disconnected = False
        # Timestamp used only when recording a message-handling failure.
        operation_started_ns = time.time_ns()
        try:
            async for message in channel_websocket:
                operation_started_ns = time.time_ns()
                channel_action = await self.map_input_message(
                    message, channel_websocket
                )

                if isinstance(channel_action, NewAudioAction):
                    if recording_session is not None:
                        recording_session.record_user_audio(channel_action.audio_bytes)
                    voice_tracing.record_call_input_audio(
                        len(channel_action.audio_bytes)
                    )
                    try:
                        await audio_sender(channel_action.audio_bytes)
                    except (
                        ASRError,
                        aiohttp.ClientConnectionError,
                        ConnectionResetError,
                        websockets.exceptions.ConnectionClosedOK,
                        websockets.exceptions.ConnectionClosedError,
                    ) as e:
                        # WebSocketASREngine drops audio on a closed socket
                        # itself; custom engines may raise, from aiohttp or
                        # the websockets library. Drop the chunk and let the
                        # ASR event stream end the call if needed.
                        logger.debug(
                            "voice_channel.audio_streaming."
                            "asr_connection_closed_drop_chunk",
                            error=str(e),
                        )
                        continue
                if not forward_non_audio_events:
                    if isinstance(channel_action, EndConversationAction):
                        is_disconnected = True
                        await self.handle_disconnect(input_queue, call_parameters)
                        break
                    continue
                if isinstance(channel_action, TextInputAction):
                    self._mark_rasa_processing_started()
                    await input_queue.put(
                        FinalTranscriptInputEvent(
                            text=channel_action.text,
                            metadata=asdict(call_parameters),
                        )
                    )
                elif isinstance(channel_action, DTMFInputAction):
                    await input_queue.put(
                        DTMFKeypressInputEvent(
                            digit=channel_action.digit,
                            metadata=asdict(call_parameters),
                        )
                    )
                elif isinstance(channel_action, PlaybackMarkerAckAction):
                    await input_queue.put(
                        PlaybackMarkerAcknowledgedInputEvent(
                            marker_id=channel_action.marker_id,
                            metadata=asdict(call_parameters),
                        )
                    )
                elif isinstance(channel_action, BotPlaybackStartedAction):
                    await input_queue.put(
                        BotPlaybackStartedInputEvent(
                            metadata=asdict(call_parameters),
                        )
                    )
                elif isinstance(channel_action, BotPlaybackStoppedAction):
                    await input_queue.put(
                        BotPlaybackStoppedInputEvent(
                            metadata=asdict(call_parameters),
                        )
                    )
                elif isinstance(channel_action, EndConversationAction):
                    logger.info(
                        "voice_channel.end_conversation_received",
                        call_id=call_parameters.call_id,
                    )
                    is_disconnected = True
                    await self.handle_disconnect(input_queue, call_parameters)
                    break
        except asyncio.CancelledError:
            # The agent may still be waiting for input. Signal session end, but
            # do not record a remote disconnect because the peer did not hang up.
            if not is_disconnected:
                logger.debug(
                    "voice_channel.audio_input_cancelled",
                    call_id=call_parameters.call_id,
                )
                await input_queue.put(SessionEndedInputEvent())
            raise
        except Exception as e:
            logger.error("voice_channel.audio_streaming_error", error=str(e))
            voice_tracing.record_channel_message_failure(
                e, start_time_ns=operation_started_ns
            )
            # Let the agent shut down cleanly even when the read loop failed.
            await self.handle_disconnect(input_queue, call_parameters)
            raise e
        else:
            if not is_disconnected:
                logger.info(
                    "voice_channel.websocket_closed_by_remote",
                    call_id=call_parameters.call_id,
                )
                await self.handle_disconnect(input_queue, call_parameters)

    async def _await_agent_shutdown(
        self,
        agent_task: asyncio.Task[Any],
        call_parameters: CallParameters,
    ) -> None:
        """Wait for the agent task to shut down after I/O has stopped.

        Bounded by `AGENT_SHUTDOWN_GRACE_PERIOD_SECONDS`. On timeout, the task is
        cancelled. Exceptions from the agent are logged and not re-raised so channel
        cleanup still runs.
        """
        if agent_task.done():
            if agent_task.cancelled():
                return
            if exc := agent_task.exception():
                logger.error(
                    "voice_channel.agent_task_failed",
                    event_info=(
                        "Agent task raised an exception before shutdown. "
                        "SessionEnded may not have been processed."
                    ),
                    call_id=call_parameters.call_id,
                    error=str(exc),
                )
            return

        try:
            # wait_for cancels agent_task on timeout and re-raises TimeoutError.
            await asyncio.wait_for(
                agent_task,
                timeout=AGENT_SHUTDOWN_GRACE_PERIOD_SECONDS,
            )
            logger.debug(
                "voice_channel.agent_task_shutdown_completed",
                event_info=(
                    "Agent task finished within the "
                    f"{AGENT_SHUTDOWN_GRACE_PERIOD_SECONDS} seconds grace period and "
                    "was not cancelled."
                ),
                call_id=call_parameters.call_id,
            )
        except Exception as e:
            # The agent task can fail with a ``TimeoutError`` of its own, such
            # as a tracker store timeout. Only ``wait_for`` cancels the task.
            if isinstance(e, asyncio.TimeoutError) and agent_task.cancelled():
                logger.error(
                    "voice_channel.agent_task_shutdown_timeout",
                    event_info=(
                        "Agent task did not finish within the "
                        f"{AGENT_SHUTDOWN_GRACE_PERIOD_SECONDS} seconds grace period "
                        "and was cancelled. SessionEnded may not have been processed."
                    ),
                    call_id=call_parameters.call_id,
                    timeout_seconds=AGENT_SHUTDOWN_GRACE_PERIOD_SECONDS,
                )
                return
            logger.error(
                "voice_channel.agent_task_failed",
                event_info=(
                    "Agent task raised an exception during shutdown. "
                    "SessionEnded may not have been processed."
                ),
                call_id=call_parameters.call_id,
                error=str(e),
            )

    def create_output_channel(
        self,
        voice_websocket: Websocket,
        tts_engine: Optional[TTSEngine],
    ) -> VoiceOutputChannel:
        """Create a matching voice output channel for this voice input channel."""
        raise NotImplementedError

    def _mark_rasa_processing_started(self) -> None:
        """Open the Rasa-processing window for the first bot message of a turn."""
        call_state.rasa_processing_start_time = time.time()
        logger.debug(
            "voice_channel.rasa_processing_window.opened",
            rasa_processing_start_time=call_state.rasa_processing_start_time,
        )

    async def handle_asr_event(
        self,
        asr_event: ASREvent,
        input_queue: ConversationQueue[VoiceInputEvent],
        call_parameters: CallParameters,
        asr_metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Handle a new event from the ASR system.

        Args:
            asr_event: The event emitted by the ASR engine.
            input_queue: Queue the resulting voice input events are put on.
            call_parameters: The call parameters collected when the call began.
            asr_metadata: Provider identifiers of the current ASR connection.
                When non-empty they are stamped onto final transcripts under the
                ``asr`` metadata key so a turn can be correlated with the
                provider's own trace.
        """
        if isinstance(asr_event, NewTranscript) and asr_event.text:
            logger.debug(
                "VoiceInputChannel.handle_asr_event.new_transcript",
                transcript=asr_event.text,
            )
            # Open the Rasa-processing window for the first bot message.
            self._mark_rasa_processing_started()

            metadata = self.build_turn_metadata(call_parameters)
            if asr_metadata:
                metadata["asr"] = asr_metadata
            event: VoiceInputEvent = FinalTranscriptInputEvent(
                text=asr_event.text,
                metadata=metadata,
            )
            await input_queue.put(event)
        elif isinstance(asr_event, UserIsSpeaking):
            logger.debug(
                "VoiceInputChannel.handle_asr_event.partial_transcript",
                transcript=asr_event.text,
            )
            event = PartialTranscriptInputEvent(
                text=asr_event.text,
                metadata=asdict(call_parameters),
            )
            await input_queue.put(event)

    async def handle_disconnect(
        self,
        input_queue: ConversationQueue[VoiceInputEvent],
        call_parameters: CallParameters,
    ) -> None:
        """Handle disconnection from the channel."""
        voice_tracing.get_current_call_root_span().record_disconnect()
        event = SessionEndedInputEvent()
        await input_queue.put(event)
