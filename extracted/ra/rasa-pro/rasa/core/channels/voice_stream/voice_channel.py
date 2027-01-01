"""CALM compatibility wrapper for the v1 voice channel channel."""

from __future__ import annotations

from types import ModuleType
from typing import TYPE_CHECKING, Tuple

import rasa.api.channels.v1.voice_stream.voice_channel._config as _v1_config
import rasa.api.channels.v1.voice_stream.voice_channel._constants as _v1_constants
import rasa.api.channels.v1.voice_stream.voice_channel._plugins.language_change as _v1_language_change  # noqa: E501
import rasa.api.channels.v1.voice_stream.voice_channel.input_channel as _v1_input
import rasa.api.channels.v1.voice_stream.voice_channel.output_channel as _v1_output
import rasa.api.channels.v1.voice_stream.voice_channel.types as _v1_types
from rasa.api.channels.v1.voice_stream.voice_channel.types import (
    VoiceMediaMode as VoiceMediaMode,
)
from rasa.core.channels.channel import InputChannel, OutputChannel

if TYPE_CHECKING:
    from rasa.api.channels.v1.voice_stream.voice_channel.types import (
        ContinueConversationAction as ContinueConversationAction,
    )
    from rasa.api.channels.v1.voice_stream.voice_channel.types import (
        DTMFInputAction as DTMFInputAction,
    )
    from rasa.api.channels.v1.voice_stream.voice_channel.types import (
        MarkerInput as MarkerInput,
    )
    from rasa.api.channels.v1.voice_stream.voice_channel.types import (
        MarkerMessageOutput as MarkerMessageOutput,
    )
    from rasa.api.channels.v1.voice_stream.voice_channel.types import (
        NewAudioAction as NewAudioAction,
    )
    from rasa.api.channels.v1.voice_stream.voice_channel.types import (
        PlaybackMarkerAckAction as PlaybackMarkerAckAction,
    )
    from rasa.api.channels.v1.voice_stream.voice_channel.types import (
        VoiceChannelAction as VoiceChannelAction,
    )

_V1_MODULES: Tuple[ModuleType, ...] = (
    _v1_input,
    _v1_output,
    _v1_types,
    _v1_config,
    _v1_constants,
    _v1_language_change,
)


class VoiceOutputChannel(_v1_output.VoiceOutputChannel, OutputChannel):
    """Compatibility import for the v1 VoiceOutputChannel channel."""


class VoiceInputChannel(_v1_input.VoiceInputChannel, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 VoiceInputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel modules."""
    for module in _V1_MODULES:
        if hasattr(module, name):
            return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
