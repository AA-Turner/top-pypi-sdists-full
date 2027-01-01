"""Interruption settings for voice conversations.

A voice channel's ``interruptions`` block and ``voice.interruptions`` in
``agent.yml`` are both an :class:`InterruptionConfig`. A call resolves them with
:func:`resolve_interruption_config`.
:mod:`rasa.core.voice.backchannel_classifier_loading` decides whether the
backchannel classifier loads.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError

from rasa.shared.exceptions import InvalidConfigException
from rasa.shared.utils.common import format_validation_error

DEFAULT_INTERRUPTION_MIN_WORDS = 3
# Tuned together with the backchannel HYPOTHESIS; re-tune when either changes.
DEFAULT_BACKCHANNEL_THRESHOLD = 0.7


class InterruptionCooldownScope(str, Enum):
    """Whether the interruption count covers the whole call or one response."""

    CALL = "call"
    RESPONSE = "response"


class InterruptionCooldown(BaseModel):
    """Cooldown after a burst of interruptions, under an ``interruptions`` block."""

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    max_interruptions: StrictInt = Field(gt=0)
    """Accepted interruptions allowed inside ``window`` before the cooldown starts."""

    window: float = Field(gt=0, allow_inf_nan=False)
    """Seconds over which accepted interruptions are counted."""

    duration: float = Field(gt=0, allow_inf_nan=False)
    """Seconds interruptions stay off once ``max_interruptions`` is exceeded."""

    scope: InterruptionCooldownScope = InterruptionCooldownScope.CALL
    """``call`` ages the count by time. ``response`` also clears it after one
    uninterrupted agent response finishes playing.
    """


class InterruptionConfig(BaseModel):
    """Whether the caller can interrupt, and how short overlapping speech is treated.

    The Inspector's default config sets ``enabled`` to ``True``. Every other
    channel starts from the defaults below. A channel or ``agent.yml`` block
    replaces only the fields it sets.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    enabled: bool = False
    """Whether the caller can interrupt while agent audio is playing or queued."""

    min_words: int = Field(default=DEFAULT_INTERRUPTION_MIN_WORDS, ge=0)
    """Speech with at least this many words interrupts without being classified."""

    backchannel_threshold: float = Field(
        default=DEFAULT_BACKCHANNEL_THRESHOLD, ge=0, le=1, allow_inf_nan=False
    )
    """Backchannel score at or above which shorter speech is ignored."""

    backchannel_classifier: bool = True
    """Whether a classifier scores speech shorter than ``min_words``. When off,
    the classifier is neither downloaded nor used, and shorter speech never
    interrupts.
    """

    cooldown: Optional[InterruptionCooldown] = None
    """Cooldown after a burst of interruptions. A block set by the channel
    replaces the agent's block as a whole.
    """


def resolve_interruption_config(
    channel: Optional[InterruptionConfig] = None,
    agent: Optional[InterruptionConfig] = None,
) -> InterruptionConfig:
    """Overlay authored fields onto the global default.

    The channel wins over the agent. A field counts only when that source set it.

    Args:
        channel: The voice channel's ``interruptions`` block.
        agent: ``voice.interruptions`` from ``agent.yml``. ``None`` for CALM.

    Returns:
        The configuration for the call.
    """
    resolved = InterruptionConfig()
    for source in (agent, channel):
        if source is None:
            continue
        # A default sitting on the field is not an override. Only keys written
        # in that block are.
        updates = {name: getattr(source, name) for name in source.model_fields_set}
        if updates:
            resolved = resolved.model_copy(update=updates)
    return resolved


def parse_interruption_config(
    value: Any, *, channel_name: Optional[str] = None
) -> InterruptionConfig:
    """Validate an authored ``interruptions`` block.

    Args:
        value: The mapping from configuration.
        channel_name: Voice channel that authored the block, named in the error.

    Returns:
        The parsed config. Omitted fields keep the defaults and are not marked
        as set.

    Raises:
        InvalidConfigException: When ``value`` is not a mapping or a field is
            invalid. The message names the field and the problem, and does not
            include the submitted value.
    """
    where = f"for channel '{channel_name}'" if channel_name is not None else ""
    if not isinstance(value, dict):
        raise InvalidConfigException(
            f"Invalid 'interruptions' configuration {where}: expected a mapping."
        )
    try:
        return InterruptionConfig.model_validate(value)
    except ValidationError as error:
        raise InvalidConfigException(
            f"Invalid 'interruptions' configuration {where}: "
            f"{format_validation_error(error, 'interruptions')}"
        ) from error
