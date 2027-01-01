"""Factory for built-in speech model providers."""

import copy
from typing import Any, Callable, Dict, Optional, Type

from rasa.api.voice.speech_model.v1.engine import (
    InterruptPlayback,
    OutputAudioSender,
    SpeechModel,
)
from rasa.api.voice.v1.audio import AudioFormat
from rasa.core.channels.voice_stream.speech_model.constants import (
    BUILT_IN_SPEECH_MODEL_NAMES,
    SPEECH_MODEL_OPENAI_LIVE,
    SPEECH_MODEL_OPENAI_REALTIME,
    SPEECH_MODEL_POLYAI_DIALOG_RSN_1,
    SPEECH_MODEL_RIME_PRISM,
)
from rasa.shared.exceptions import InvalidConfigException


def load_openai_live() -> Type[SpeechModel]:
    from rasa.api.voice.speech_model.v1.openai_live import (
        OpenAILiveEngine,
    )

    return OpenAILiveEngine


def load_openai_realtime() -> Type[SpeechModel]:
    from rasa.api.voice.speech_model.v1.openai import (
        OpenAIRealtimeEngine,
    )

    return OpenAIRealtimeEngine


def load_polyai_dialog_rsn_1() -> Type[SpeechModel]:
    from rasa.api.voice.speech_model.v1.polyai import (
        PolyAIDialogEngine,
    )

    return PolyAIDialogEngine


def load_rime_prism() -> Type[SpeechModel]:
    from rasa.api.voice.speech_model.v1.rime_prism import (
        RimePrismEngine,
    )

    return RimePrismEngine


BUILT_IN_SPEECH_MODELS: Dict[str, Callable[[], Type[SpeechModel]]] = {
    SPEECH_MODEL_OPENAI_LIVE: load_openai_live,
    SPEECH_MODEL_OPENAI_REALTIME: load_openai_realtime,
    SPEECH_MODEL_POLYAI_DIALOG_RSN_1: load_polyai_dialog_rsn_1,
    SPEECH_MODEL_RIME_PRISM: load_rime_prism,
}


def speech_model_from_config(
    speech_model_config: Dict[str, Any],
    audio_format: AudioFormat,
    output_audio_sender: Optional[OutputAudioSender] = None,
    interrupt_playback: Optional[InterruptPlayback] = None,
) -> SpeechModel:
    """Create a speech model from voice channel credentials."""
    if not speech_model_config:
        raise InvalidConfigException("Speech model configuration cannot be empty.")

    config = copy.copy(speech_model_config)
    name = config.pop("name", None)
    loader = BUILT_IN_SPEECH_MODELS.get(name.lower() if isinstance(name, str) else "")
    if loader is None:
        valid_names = ", ".join(
            f"'{model_name}'" for model_name in BUILT_IN_SPEECH_MODEL_NAMES
        )
        raise InvalidConfigException(
            f"Speech model configuration 'name' must be one of: {valid_names}."
        )

    model_class = loader()
    return model_class.from_config_dict(
        config,
        audio_format,
        output_audio_sender,
        interrupt_playback,
    )
