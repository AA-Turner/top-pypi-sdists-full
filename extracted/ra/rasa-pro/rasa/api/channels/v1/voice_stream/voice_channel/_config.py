"""Parsing of voice channel settings and creation of ASR and TTS engines."""

from __future__ import annotations

import copy
from typing import (
    Any,
    Dict,
    List,
    Optional,
)

from rasa.api.channels.v1.voice_stream.voice_channel._constants import (
    DEFAULT_MIN_DELAY_AFTER_FILLER_BOT_MESSAGES_SECONDS,
    DEFAULT_MIN_DELAY_BETWEEN_BOT_MESSAGES_SECONDS,
)
from rasa.api.voice.asr._factory import open_asr_engine
from rasa.api.voice.tts._builtins import BUILT_IN_TTS_ENGINES
from rasa.api.voice.tts._factory import open_tts_engine
from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.core.channels.voice_stream.asr import BUILT_IN_ASR_ENGINES
from rasa.core.channels.voice_stream.asr.asr_engine import ASREngine
from rasa.core.channels.voice_stream.audio_bytes import AudioFormat
from rasa.core.voice.call_config import CallSilenceTimeout
from rasa.core.voice.silence import SilenceTimeoutSource
from rasa.shared.core.constants import GLOBAL_SILENCE_TIMEOUT_DEFAULT_VALUE
from rasa.shared.exceptions import InvalidConfigException
from rasa.shared.utils.common import (
    class_from_module_path,
    mark_as_beta_feature,
)
from rasa.shared.utils.io import raise_deprecation_warning


def resolve_call_silence_timeout(
    channel_silence_timeout: Optional[float],
    agent_silence_timeout: Optional[float],
) -> CallSilenceTimeout:
    """Prefer the channel timeout, then the agent timeout, then the default.

    The channel value is the voice-channel ``silence_timeout``. The agent value
    comes from the loaded processor and is ``None`` for CALM.
    """
    if channel_silence_timeout is not None:
        return CallSilenceTimeout(
            timeout=float(channel_silence_timeout),
            source=SilenceTimeoutSource.CHANNEL,
        )
    if agent_silence_timeout is not None:
        return CallSilenceTimeout(
            timeout=float(agent_silence_timeout),
            source=SilenceTimeoutSource.AGENT,
        )
    return CallSilenceTimeout(
        timeout=GLOBAL_SILENCE_TIMEOUT_DEFAULT_VALUE,
        source=SilenceTimeoutSource.DEFAULT,
    )


def _configured_engine_key(config: Dict[str, Any], kind: str) -> str:
    """Return the engine id, preferring ``provider`` over deprecated ``name``."""
    provider = config.get("provider")
    name = config.get("name")
    has_provider = isinstance(provider, str) and bool(provider.strip())
    has_name = isinstance(name, str) and bool(name.strip())
    if has_provider and has_name:
        raise_deprecation_warning(
            f"{kind} config field 'name' is deprecated. "
            "It is ignored because 'provider' is set."
        )
    elif has_name:
        raise_deprecation_warning(
            f"{kind} config field 'name' is deprecated. Use 'provider' instead."
        )
    if has_provider:
        return str(provider).strip()
    if has_name:
        return str(name).strip()
    raise ValueError(
        f"{kind} configuration must contain 'provider' specifying the engine type"
    )


def asr_engine_from_config(
    asr_config: Dict,
    format: AudioFormat,
    language: str,
    additional_languages: Optional[List[str]] = None,
) -> ASREngine:
    if not asr_config:
        raise ValueError("ASR configuration dictionary cannot be empty")

    asr_config = copy.copy(asr_config)
    name = _configured_engine_key(asr_config, "ASR")
    asr_config.pop("provider", None)
    asr_config.pop("name", None)

    built_in_asr_engine_loader = BUILT_IN_ASR_ENGINES.get(name.lower())

    if built_in_asr_engine_loader:
        clazz = built_in_asr_engine_loader()
        return open_asr_engine(
            clazz, asr_config, format, language, additional_languages
        )
    else:
        mark_as_beta_feature("Custom ASR Engine")
        try:
            asr_engine_class = class_from_module_path(name)
            return open_asr_engine(
                asr_engine_class, asr_config, format, language, additional_languages
            )
        except NameError:
            raise InvalidConfigException(
                f"Failed to initialize ASR Engine with type '{name}'. "
                f"Please make sure the method `from_config_dict`is implemented."
            )
        except TypeError as e:
            raise InvalidConfigException(
                f"Failed to initialize ASR Engine with type '{name}'. "
                f"Invalid configuration provided. "
                f"Error: {e}"
            )


def tts_engine_from_config(
    tts_config: Dict,
    format: AudioFormat,
    language: str,
    additional_languages: Optional[List[str]] = None,
) -> TTSEngine:
    if not tts_config:
        raise ValueError("TTS configuration dictionary cannot be empty")

    tts_config = copy.copy(tts_config)
    name = _configured_engine_key(tts_config, "TTS")
    tts_config.pop("provider", None)
    tts_config.pop("name", None)

    tts_engine_loader = BUILT_IN_TTS_ENGINES.get(name.lower())
    if tts_engine_loader:
        clazz = tts_engine_loader()
        return open_tts_engine(
            clazz, tts_config, format, language, additional_languages
        )
    else:
        mark_as_beta_feature("Custom TTS Engine")
        try:
            tts_engine_class = class_from_module_path(name)
            return open_tts_engine(
                tts_engine_class, tts_config, format, language, additional_languages
            )
        except NameError:
            raise InvalidConfigException(
                f"Failed to initialize TTS Engine with type '{name}'. "
                f"Please make sure the method `from_config_dict`is implemented."
            )
        except TypeError as e:
            raise InvalidConfigException(
                f"Failed to initialize TTS Engine with type '{name}'. "
                f"Invalid configuration provided. "
                f"Error: {e}"
            )


def parse_message_pause(value: Any, *, key: str, default: float) -> float:
    """Returns a configured pause between agent messages, in seconds.

    Raises:
        InvalidConfigException: If the value is not a non-negative number.
    """
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise InvalidConfigException(
            f"Invalid `{key}` value '{value}'. "
            f"It must be a number of seconds greater than or equal to 0."
        )
    return float(value)


def parse_pause_after_filler(value: Any) -> float:
    """Returns the configured pause after a filler message, in seconds."""
    return parse_message_pause(
        value,
        key="pause_after_filler",
        default=DEFAULT_MIN_DELAY_AFTER_FILLER_BOT_MESSAGES_SECONDS,
    )


def parse_pause_between_messages(value: Any) -> float:
    """Returns the configured pause between consecutive agent messages, in seconds."""
    return parse_message_pause(
        value,
        key="pause_between_messages",
        default=DEFAULT_MIN_DELAY_BETWEEN_BOT_MESSAGES_SECONDS,
    )
