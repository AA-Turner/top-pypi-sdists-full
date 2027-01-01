"""Speech-boundary timing for Pipecat transcript turns.

This observer deliberately keeps timing independent from audio recording. It
uses Pipecat's VAD and transport speaking frames, so discarding recorded audio
does not discard the information needed to build an accurate transcript
timeline.
"""

import time
from dataclasses import dataclass
from typing import Dict, List, Optional

from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    FunctionCallInProgressFrame,
    FunctionCallResultFrame,
    InterruptionFrame,
    TTSStartedFrame,
    TTSStoppedFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.observers.base_observer import BaseObserver, FramePushed
from pipecat.processors.frame_processor import FrameDirection


@dataclass
class SpeechInterval:
    start: float
    end: float


class SpeechTimingObserver(BaseObserver):
    """Collect user, bot, and function-call timing without retaining audio."""

    def __init__(self, max_frames: int = 200):
        super().__init__()
        self.user_intervals: List[SpeechInterval] = []
        self.bot_intervals: List[SpeechInterval] = []
        self.tts_intervals: List[SpeechInterval] = []
        # Keyed by tool_call_id: when each call started, kept for calls that never
        # return, and the start-to-latest-result interval for calls that did.
        self.function_starts: Dict[str, float] = {}
        self.function_intervals: Dict[str, SpeechInterval] = {}
        # A tool frame is seen again at each later stage, after the reply's audio
        # has pushed it out of the duplicate window; key tool timing by the frame
        # itself so only its first sighting counts, and a new call or result that
        # reuses an id still updates it.
        self._function_start_frames: Dict[str, int] = {}
        self._function_result_frames: Dict[str, int] = {}

        self._user_start: Optional[float] = None
        self._bot_start: Optional[float] = None
        self._tts_start: Optional[float] = None
        self._processed_frames: set = set()
        self._frame_history: List[int] = []
        self._max_frames = max_frames

    def _seen(self, frame) -> bool:
        if frame.id in self._processed_frames:
            return True
        self._processed_frames.add(frame.id)
        self._frame_history.append(frame.id)
        if len(self._frame_history) > self._max_frames:
            expired = self._frame_history.pop(0)
            self._processed_frames.discard(expired)
        return False

    @staticmethod
    def _append_interval(intervals: List[SpeechInterval], start: Optional[float], end: float):
        if start is not None and end >= start:
            intervals.append(SpeechInterval(start=start, end=end))

    async def on_push_frame(self, data: FramePushed):
        # All relevant input and output signals are emitted downstream. Ignoring
        # upstream siblings also prevents duplicate BotStarted/BotStopped events.
        if data.direction != FrameDirection.DOWNSTREAM or self._seen(data.frame):
            return

        frame = data.frame
        now = time.time()

        if isinstance(frame, VADUserStartedSpeakingFrame):
            user_start = frame.timestamp - frame.start_secs
            self._user_start = user_start
            # A user starting while the bot is speaking is a barge-in. Clip the
            # bot interval at the actual user speech onset.
            if self._bot_start is not None:
                self._append_interval(self.bot_intervals, self._bot_start, user_start)
                self._bot_start = None
        elif isinstance(frame, VADUserStoppedSpeakingFrame):
            user_end = frame.timestamp - frame.stop_secs
            self._append_interval(self.user_intervals, self._user_start, user_end)
            self._user_start = None
        elif isinstance(frame, BotStartedSpeakingFrame):
            if self._bot_start is None:
                self._bot_start = now
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._append_interval(self.bot_intervals, self._bot_start, now)
            self._bot_start = None
        elif isinstance(frame, TTSStartedFrame):
            if self._tts_start is None:
                self._tts_start = now
        elif isinstance(frame, TTSStoppedFrame):
            self._append_interval(self.tts_intervals, self._tts_start, now)
            self._tts_start = None
        elif isinstance(frame, InterruptionFrame):
            self._append_interval(self.bot_intervals, self._bot_start, now)
            self._bot_start = None
        elif isinstance(frame, FunctionCallInProgressFrame):
            if self._function_start_frames.get(frame.tool_call_id) != frame.id:
                self._function_start_frames[frame.tool_call_id] = frame.id
                self.function_starts[frame.tool_call_id] = now
        elif isinstance(frame, FunctionCallResultFrame):
            call_id = frame.tool_call_id
            start = self.function_starts.get(call_id)
            if start is not None and self._function_result_frames.get(call_id) != frame.id:
                self._function_result_frames[call_id] = frame.id
                self.function_intervals[call_id] = SpeechInterval(start, now)

    def finalize_open_intervals(self):
        """Close any interval left open when a transport disconnects abruptly."""
        now = time.time()
        self._append_interval(self.user_intervals, self._user_start, now)
        self._append_interval(self.bot_intervals, self._bot_start, now)
        self._append_interval(self.tts_intervals, self._tts_start, now)
        self._user_start = None
        self._bot_start = None
        self._tts_start = None

