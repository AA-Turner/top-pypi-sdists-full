"""Decide whether short overlapping speech is a backchannel."""

from __future__ import annotations

import asyncio
import string
from typing import Any, Optional

import structlog

from rasa.core.voice.event_composition.handlers.barge_in.verdict import BargeInVerdict
from rasa.exceptions import MissingDependencyException

from .classifiers.constants import TIMEOUT_SECONDS
from .classifiers.protocol import BackchannelClassifier

structlogger = structlog.get_logger()

_PUNCTUATION_TABLE = str.maketrans("", "", string.punctuation)


class BackchannelDetector:
    """Decide whether user speech during agent playback is a barge-in.

    Speech of at least ``min_words`` words always interrupts the agent. It is
    accepted without asking the classifier.

    Shorter speech may be a backchannel, such as "uh huh" or "okay", which
    should not interrupt. The classifier scores it: a score at or above
    ``threshold`` means a backchannel, so the speech is ignored, and a lower
    score means a real interruption, so it is accepted.

    When the classifier cannot decide, speech shorter than ``min_words`` is
    ignored, so only ``min_words`` decides whether speech interrupts. That
    covers a classifier that is not loaded, fails, or exceeds
    ``timeout_seconds``, and calls with ``backchannel_classifier`` off, where it
    is never asked.
    """

    def __init__(
        self,
        classifier: Optional[BackchannelClassifier],
        *,
        min_words: int,
        threshold: float,
        timeout_seconds: float = TIMEOUT_SECONDS,
        backchannel_classifier: bool = True,
    ) -> None:
        """Create a detector for one call.

        Args:
            classifier: Scores short speech. ``None`` when it could not be loaded.
            min_words: Speech with at least this many words is always accepted.
            threshold: Score at or above which short speech is a backchannel.
            timeout_seconds: How long one score may take before the call
                treats the classifier as unavailable.
            backchannel_classifier: When ``False``, short speech is ignored
                without asking ``classifier``.
        """
        self._classifier = classifier
        self._min_words = min_words
        self._threshold = threshold
        self._timeout_seconds = timeout_seconds
        self._backchannel_classifier = backchannel_classifier

    async def detect(self, transcript: str, bot_text: Optional[str]) -> BargeInVerdict:
        """Return the barge-in verdict for ``transcript`` heard during ``bot_text``.

        Args:
            transcript: The caller's words.
            bot_text: The agent utterance playing now, when there is one.
        """
        word_count = len(transcript.translate(_PUNCTUATION_TABLE).split())
        metadata: dict[str, Any] = {
            "word_count": word_count,
            "min_words": self._min_words,
        }
        if word_count >= self._min_words:
            return BargeInVerdict(
                accepted=True, reason="word_threshold_reached", metadata=metadata
            )
        if not self._backchannel_classifier:
            return BargeInVerdict(
                accepted=False,
                reason="below_min_words",
                description=(
                    f"fewer than {self._min_words} words; "
                    "backchannel classifier is off"
                ),
                metadata={**metadata, "backchannel_classifier": False},
            )

        try:
            if self._classifier is None:
                raise MissingDependencyException("Backchannel model is not loaded.")
            score = await asyncio.wait_for(
                asyncio.to_thread(self._classifier.score, transcript, bot_text),
                self._timeout_seconds,
            )
        # Barge-in runs inside live calls: an unusable model must degrade to the
        # word-count rule rather than abort event composition for the call.
        except Exception as error:
            error_type = type(error).__name__
            structlogger.warning(
                "barge_in.nli_detector.fallback", error_type=error_type
            )
            return BargeInVerdict(
                accepted=False,
                reason="below_min_words",
                description=(
                    f"fewer than {self._min_words} words; "
                    f"backchannel model unavailable ({error_type})"
                ),
                metadata={**metadata, "nli_fallback_error": error_type},
            )

        metadata.update(
            backchannel_score=round(score, 4),
            backchannel_threshold=self._threshold,
            has_bot_text=bot_text is not None,
        )
        if score >= self._threshold:
            return BargeInVerdict(
                accepted=False,
                reason="backchannel",
                description=f"backchannel (score {score:.2f} ≥ {self._threshold:.2f})",
                metadata=metadata,
            )
        return BargeInVerdict(
            accepted=True,
            reason="not_backchannel",
            description=(
                f"not a backchannel (score {score:.2f} < {self._threshold:.2f})"
            ),
            metadata=metadata,
        )
