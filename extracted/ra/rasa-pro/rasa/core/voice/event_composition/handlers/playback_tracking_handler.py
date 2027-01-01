"""Playback tracking event composition handler."""

from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from contextlib import suppress
from dataclasses import dataclass, field
from functools import partial
from typing import Any, Callable, ClassVar, Coroutine, Dict, List, Optional, Sequence

import structlog

from rasa.core.channels.voice_stream.call_state import call_state
from rasa.core.channels.voice_stream.channel_controller.channel_controller import (
    ChannelCommand,
    ChannelController,
)
from rasa.core.voice.event_composition.events.constants import (
    RESPONSE_EVENT_ID_METADATA_KEY,
)
from rasa.core.voice.event_composition.events.input_events import (
    HangupRequestedInputEvent,
    InputEvent,
    LocalPlaybackAudioSentInputEvent,
    LocalPlaybackUtteranceStartedInputEvent,
    LocalPlaybackWordTimestampsInputEvent,
    MarkerType,
    PlaybackDrainRequestedInputEvent,
    PlaybackMarkerAcknowledgedInputEvent,
    PlaybackMarkerSentInputEvent,
    PlaybackObservationResetInputEvent,
    SessionEndedInputEvent,
    SpeechModelResponseContextInputEvent,
)
from rasa.core.voice.event_composition.handlers.protocol import RawEventTypes
from rasa.shared.core.playback_marker import (
    ACKNOWLEDGED_INTERMEDIATE_MARKERS_METADATA_KEY,
    BARGE_IN_PLAYBACK_METADATA_KEY,
    PlaybackPosition,
    PlaybackPositionKind,
)

structlogger = structlog.get_logger()

MAX_RETAINED_UTTERANCES = 32
MAX_PLAYBACK_LAG_MS = 2000.0
PLAYOUT_COMPLETION_GRACE_SECONDS = 0.25
HANGUP_SPEECH_START_TIMEOUT_SECONDS = 5.0
HANGUP_MAX_WAIT_SECONDS = 30.0

_OUTPUT_EVENTS = (
    LocalPlaybackUtteranceStartedInputEvent,
    LocalPlaybackAudioSentInputEvent,
    LocalPlaybackWordTimestampsInputEvent,
    PlaybackMarkerSentInputEvent,
    PlaybackMarkerAcknowledgedInputEvent,
)


@dataclass
class _LocalUtterance:
    """One output message positioned on Rasa's local audio timeline."""

    utterance_id: str
    start_audio_ms: float
    response_event_id: Optional[str] = None
    text: Optional[str] = None
    audio_ms: float = 0.0
    start_time: Optional[float] = None
    word_positions: List[PlaybackPosition] = field(default_factory=list)

    def add_word_positions(self, positions: Sequence[PlaybackPosition]) -> None:
        """Merge new word positions, ignoring duplicates and non-word positions."""
        known = set(self.word_positions)
        self.word_positions.extend(
            position
            for position in dict.fromkeys(positions)
            if position.kind is PlaybackPositionKind.WORD and position not in known
        )
        self.word_positions.sort(key=lambda position: position.offset_ms)


@dataclass(frozen=True)
class _LagSample:
    """An END marker whose acknowledgement measures the transport playback lag."""

    marker_id: str
    response_event_id: str
    expected_offset_ms: float


def _log_task_failure(event_key: str, task: asyncio.Task[None]) -> None:
    if task.cancelled():
        return
    error = task.exception()
    if error is not None:
        structlogger.error(event_key, error_type=type(error).__name__)


class PlaybackTrackingHandler:
    """Track output audio on a local playout clock and publish its active state.

    Rasa knows how much audio it sent and when, so it estimates what the caller
    has heard without waiting for the client. One marker acknowledgement per call
    samples the transport lag that the estimate adds.
    """

    interested_in: ClassVar[RawEventTypes] = [
        PlaybackMarkerSentInputEvent,
        PlaybackMarkerAcknowledgedInputEvent,
        LocalPlaybackUtteranceStartedInputEvent,
        LocalPlaybackAudioSentInputEvent,
        LocalPlaybackWordTimestampsInputEvent,
        HangupRequestedInputEvent,
        PlaybackDrainRequestedInputEvent,
        PlaybackObservationResetInputEvent,
        SpeechModelResponseContextInputEvent,
        SessionEndedInputEvent,
    ]

    def __init__(self, channel_controller: Optional[ChannelController] = None) -> None:
        """Create a playback tracking handler.

        Args:
            channel_controller: Used to hang up once playback finishes.
        """
        self._channel_controller = channel_controller
        self._on_playback_idle: List[Callable[[], None]] = []
        self._hangup_triggered = False
        self._hangup_waiting_for_model_response = False
        self._speech_model_response_context_active = False
        self._model_hangup_task: Optional[asyncio.Task[None]] = None
        self._audio_end_time: Optional[float] = None
        self._frozen_played_audio_ms: Optional[float] = None
        self._audio_sent_ms = 0.0
        self._utterances: OrderedDict[str, _LocalUtterance] = OrderedDict()
        self._playout_timer: Optional[asyncio.TimerHandle] = None
        self._playout_finish_task: Optional[asyncio.Task[None]] = None
        self._playout_started = asyncio.Event()
        self._playout_idle = asyncio.Event()
        self._playout_idle.set()
        self._playback_waiters: set[asyncio.Future[None]] = set()
        self._lag_sample: Optional[_LagSample] = None
        self._lag_sampled = False
        self._estimated_playback_lag_ms = 0.0

    async def handle(self, event: InputEvent) -> None:
        """Update playback state on the shared call state for one event."""
        # Output reported after a barge-in must not re-enable bot audio.
        if call_state.user_has_floor and isinstance(event, _OUTPUT_EVENTS):
            return
        match event:
            case SessionEndedInputEvent():
                if self._model_hangup_task is not None:
                    self._model_hangup_task.cancel()
                    self._model_hangup_task = None
                for waiter in self._playback_waiters:
                    waiter.cancel()
                self._playback_waiters.clear()
            case LocalPlaybackUtteranceStartedInputEvent():
                self._utterance(event.utterance_id, event.text, event.response_event_id)
            case LocalPlaybackAudioSentInputEvent():
                self._record_audio_sent(event)
            case LocalPlaybackWordTimestampsInputEvent():
                self._utterance(event.utterance_id).add_word_positions(event.positions)
            case PlaybackMarkerSentInputEvent():
                self._sample_marker_sent(event)
            case PlaybackMarkerAcknowledgedInputEvent():
                self._sample_marker_acknowledged(event)
            case HangupRequestedInputEvent():
                await self._handle_hangup_requested()
            case PlaybackDrainRequestedInputEvent():
                if self._playout_idle.is_set():
                    if not event.completion.done():
                        event.completion.set_result(None)
                else:
                    self._playback_waiters.add(event.completion)
                    event.completion.add_done_callback(self._playback_waiters.discard)
            case PlaybackObservationResetInputEvent():
                self._playout_started.clear()
                if not call_state.is_bot_audio_active:
                    self._playout_idle.set()
            case SpeechModelResponseContextInputEvent():
                self._speech_model_response_context_active = event.active
                if not event.active:
                    self._start_model_hangup_wait()

    def add_playback_idle_hook(self, hook: Callable[[], None]) -> None:
        """Run ``hook`` when agent audio goes idle without a barge-in clear.

        The composer wires this to the barge-in handler so a response-scoped
        count can reset. ``clear_playback_state`` does not call it: that path
        is a barge-in, and must not look like an uninterrupted response.
        """
        self._on_playback_idle.append(hook)

    def freeze_playback_for_barge_in(self) -> None:
        """Freeze the estimated heard position while the provider stops TTS."""
        self._frozen_played_audio_ms = self._played_audio_ms()
        self._cancel_playout_timer()
        self._audio_end_time = None
        self._playout_started.clear()
        self._playout_idle.set()
        self._complete_playback_waiters()
        call_state.is_bot_audio_active = False

    def clear_playback_state(self) -> None:
        """Drop the interrupted reply's timeline once its context is captured."""
        self.freeze_playback_for_barge_in()
        self._frozen_played_audio_ms = None
        self._audio_sent_ms = 0.0
        self._utterances.clear()
        self._lag_sample = None

    def get_barge_in_metadata(self) -> Optional[Dict[str, Any]]:
        """Return the response and heard words of the interrupted utterance."""
        if not call_state.is_bot_audio_active and self._frozen_played_audio_ms is None:
            return None
        utterance, played_offset_ms = self._current_position()
        if utterance is None:
            return None
        metadata: Dict[str, Any] = {}
        if utterance.response_event_id is not None:
            metadata[RESPONSE_EVENT_ID_METADATA_KEY] = utterance.response_event_id
        heard_positions = [
            position.as_metadata()
            for position in utterance.word_positions
            if position.offset_ms <= played_offset_ms
        ]
        structlogger.debug(
            "playback_tracking_handler.barge_in_position",
            utterance_id=utterance.utterance_id,
            played_offset_ms=round(played_offset_ms),
            utterance_audio_ms=round(utterance.audio_ms),
            word_count=len(utterance.word_positions),
            heard_word_count=len(heard_positions),
            estimated_lag_ms=round(self._estimated_playback_lag_ms),
        )
        if heard_positions:
            metadata[ACKNOWLEDGED_INTERMEDIATE_MARKERS_METADATA_KEY] = heard_positions
        return {BARGE_IN_PLAYBACK_METADATA_KEY: metadata} if metadata else None

    def get_playing_bot_text(self) -> Optional[str]:
        """Return the text of the utterance the caller is hearing, if any."""
        if not call_state.is_bot_audio_active:
            return None
        utterance, _ = self._current_position()
        return utterance.text if utterance is not None else None

    def _utterance(
        self,
        utterance_id: str,
        text: Optional[str] = None,
        response_event_id: Optional[str] = None,
    ) -> _LocalUtterance:
        """Return the utterance, creating it at the current end of sent audio."""
        utterance = self._utterances.get(utterance_id)
        if utterance is None:
            utterance = _LocalUtterance(
                utterance_id, start_audio_ms=self._audio_sent_ms
            )
            self._utterances[utterance_id] = utterance
            if len(self._utterances) > MAX_RETAINED_UTTERANCES:
                self._utterances.popitem(last=False)
        # Streamed text only grows, so the longest text is the latest.
        if text and (utterance.text is None or len(text) >= len(utterance.text)):
            utterance.text = text
        if response_event_id is not None:
            utterance.response_event_id = response_event_id
        return utterance

    def _record_audio_sent(self, event: LocalPlaybackAudioSentInputEvent) -> None:
        utterance = (
            self._utterance(event.utterance_id, event.text, event.response_event_id)
            if event.utterance_id is not None
            else None
        )
        self._audio_sent_ms += event.duration_seconds * 1000
        if event.duration_seconds <= 0:
            return
        now = event.created_at_monotonic
        audio_start_time = max(now, self._audio_end_time or now)
        if utterance is not None:
            if utterance.start_time is None:
                utterance.start_time = audio_start_time
            utterance.audio_ms += event.duration_seconds * 1000
        self._audio_end_time = audio_start_time + event.duration_seconds
        call_state.is_bot_audio_active = True
        self._playout_started.set()
        self._playout_idle.clear()
        self._schedule_playout_timer()

    async def _handle_hangup_requested(self) -> None:
        call_state.hangup_requested = True
        self._hangup_waiting_for_model_response = (
            self._speech_model_response_context_active
        )
        if self._hangup_waiting_for_model_response:
            return
        if call_state.is_bot_audio_active:
            # Re-schedule so the timer includes the hangup grace period.
            self._schedule_playout_timer(reset=True)
        else:
            await self._trigger_hangup()

    def _start_model_hangup_wait(self) -> None:
        if not self._hangup_waiting_for_model_response:
            return
        self._hangup_waiting_for_model_response = False
        if self._model_hangup_task is not None:
            self._model_hangup_task.cancel()
        self._model_hangup_task = self._spawn(
            self._hangup_after_model_speech(),
            "playback_tracking_handler.model_hangup_failed",
        )

    async def _hangup_after_model_speech(self) -> None:
        """Let the model speak the delegated result, then hang up."""
        with suppress(asyncio.TimeoutError):
            await asyncio.wait_for(
                self._playout_started.wait(), HANGUP_SPEECH_START_TIMEOUT_SECONDS
            )
            await asyncio.wait_for(self._playout_idle.wait(), HANGUP_MAX_WAIT_SECONDS)
        await self._trigger_hangup()

    def _seconds_until_playout_end(self) -> Optional[float]:
        if self._audio_end_time is None:
            return None
        grace = PLAYOUT_COMPLETION_GRACE_SECONDS if call_state.hangup_requested else 0
        return (
            self._audio_end_time
            + self._estimated_playback_lag_ms / 1000
            + grace
            - time.monotonic()
        )

    def _schedule_playout_timer(self, reset: bool = False) -> None:
        if self._playout_timer is not None:
            if not reset:
                return
            self._cancel_playout_timer()
        remaining = self._seconds_until_playout_end()
        if remaining is None:
            return
        self._playout_timer = asyncio.get_running_loop().call_later(
            max(0.0, remaining), self._playout_timer_fired
        )

    def _cancel_playout_timer(self) -> None:
        if self._playout_timer is not None:
            self._playout_timer.cancel()
            self._playout_timer = None

    def _playout_timer_fired(self) -> None:
        self._playout_timer = None
        self._playout_finish_task = self._spawn(
            self._finish_playout(), "playback_tracking_handler.playout_finish_failed"
        )

    async def _finish_playout(self) -> None:
        remaining = self._seconds_until_playout_end()
        if remaining is None:
            return
        if remaining > 0:
            self._schedule_playout_timer()
            return
        self._audio_end_time = None
        call_state.is_bot_audio_active = False
        self._playout_idle.set()
        self._complete_playback_waiters()
        for hook in self._on_playback_idle:
            hook()
        if call_state.hangup_requested and not self._hangup_waiting_for_model_response:
            await self._trigger_hangup()

    def _complete_playback_waiters(self) -> None:
        waiters, self._playback_waiters = self._playback_waiters, set()
        for waiter in waiters:
            if not waiter.done():
                waiter.set_result(None)

    def _current_position(self) -> tuple[Optional[_LocalUtterance], float]:
        """Return the utterance being heard and the heard offset within it."""
        played_ms = self._played_audio_ms()
        utterance: Optional[_LocalUtterance] = None
        for utterance in reversed(self._utterances.values()):
            if utterance.start_audio_ms <= played_ms:
                offset_ms = min(
                    utterance.audio_ms, played_ms - utterance.start_audio_ms
                )
                return utterance, offset_ms
        # Nothing heard yet: the earliest retained utterance is up next.
        return utterance, 0.0

    def _played_audio_ms(self) -> float:
        if self._frozen_played_audio_ms is not None:
            return self._frozen_played_audio_ms
        remaining_ms = (
            max(0.0, self._audio_end_time - time.monotonic()) * 1000
            if self._audio_end_time is not None
            else 0.0
        )
        return max(
            0.0, self._audio_sent_ms - remaining_ms - self._estimated_playback_lag_ms
        )

    def _sample_marker_sent(self, event: PlaybackMarkerSentInputEvent) -> None:
        if (
            event.marker_type != MarkerType.END
            or event.response_event_id is None
            or self._lag_sampled
            or self._lag_sample is not None
        ):
            return
        utterance = self._utterance_for_response(event.response_event_id)
        expected_offset_ms = event.total_audio_duration_ms or (
            utterance.audio_ms if utterance is not None else None
        )
        if expected_offset_ms is not None:
            self._lag_sample = _LagSample(
                event.marker_id, event.response_event_id, expected_offset_ms
            )

    def _sample_marker_acknowledged(
        self, event: PlaybackMarkerAcknowledgedInputEvent
    ) -> None:
        sample = self._lag_sample
        if sample is None or sample.marker_id != event.marker_id:
            return
        self._lag_sample = None
        utterance = self._utterance_for_response(sample.response_event_id)
        if utterance is None or utterance.start_time is None:
            return
        observed_lag_seconds = (
            time.monotonic() - utterance.start_time - sample.expected_offset_ms / 1000
        )
        self._estimated_playback_lag_ms = min(
            MAX_PLAYBACK_LAG_MS, max(0.0, observed_lag_seconds * 1000)
        )
        self._lag_sampled = True
        structlogger.debug(
            "playback_tracking_handler.lag_sampled",
            observed_lag_ms=round(observed_lag_seconds * 1000),
            estimated_lag_ms=round(self._estimated_playback_lag_ms),
        )
        self._schedule_playout_timer()

    def _utterance_for_response(
        self, response_event_id: str
    ) -> Optional[_LocalUtterance]:
        return next(
            (
                utterance
                for utterance in reversed(self._utterances.values())
                if utterance.response_event_id == response_event_id
            ),
            None,
        )

    async def _trigger_hangup(self) -> None:
        if self._hangup_triggered or self._channel_controller is None:
            return
        self._hangup_triggered = True
        structlogger.debug("playback_tracking_handler.hangup.trigger")
        await self._channel_controller.invoke(ChannelCommand.HANGUP)

    @staticmethod
    def _spawn(
        coroutine: Coroutine[Any, Any, None], failure_event: str
    ) -> asyncio.Task[None]:
        task = asyncio.create_task(coroutine)
        task.add_done_callback(partial(_log_task_failure, failure_event))
        return task
