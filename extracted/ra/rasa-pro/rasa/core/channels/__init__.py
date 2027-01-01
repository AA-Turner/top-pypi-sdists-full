# ruff: noqa: I001
"""Builtin channel registry.

Imports are lazy. A published channel module imports helpers from this package
while it is still loading, and an eager registry would import that module again
before its classes exist.
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List, Optional, Text, Type

from rasa.core.channels.channel import (
    CollectingOutputChannel,
    InputChannel,
    OnNewMessageType,
    OutputChannel,
    OutputDeliveryResult,
    RuntimeAgent,
    UserMessage,
    requires_basic_auth,
)

_CHANNEL_MODULES: Dict[str, tuple[str, str]] = {
    "SocketIOInput": ("rasa.core.channels.socketio", "SocketIOInput"),
    "BotFrameworkInput": ("rasa.core.channels.botframework", "BotFrameworkInput"),
    "CallbackInput": ("rasa.core.channels.callback", "CallbackInput"),
    "CmdlineInput": ("rasa.core.channels.console", "CmdlineInput"),
    "RestInput": ("rasa.core.channels.rest", "RestInput"),
    "JambonzVoiceReadyInput": (
        "rasa.core.channels.voice_ready.jambonz",
        "JambonzVoiceReadyInput",
    ),
    "AudiocodesInput": (
        "rasa.core.channels.voice_ready.audiocodes",
        "AudiocodesInput",
    ),
    "BrowserAudioInputChannel": (
        "rasa.core.channels.voice_stream.browser_audio",
        "BrowserAudioInputChannel",
    ),
    "ChirpInputChannel": (
        "rasa.core.channels.voice_stream.chirp",
        "ChirpInputChannel",
    ),
    "JsonAudioInputChannel": (
        "rasa.core.channels.voice_stream.json_audio",
        "JsonAudioInputChannel",
    ),
    "WebsocketsInputChannel": (
        "rasa.core.channels.voice_stream.websockets",
        "WebsocketsInputChannel",
    ),
    "HangoutsInput": ("rasa.core.channels.hangouts", "HangoutsInput"),
    "GenesysInputChannel": (
        "rasa.core.channels.voice_stream.genesys",
        "GenesysInputChannel",
    ),
    "InspectorInputChannel": ("rasa.core.channels.inspector", "InspectorInputChannel"),
    "AudiocodesVoiceInputChannel": (
        "rasa.core.channels.voice_stream.audiocodes",
        "AudiocodesVoiceInputChannel",
    ),
    "JambonzStreamInputChannel": (
        "rasa.core.channels.voice_stream.jambonz",
        "JambonzStreamInputChannel",
    ),
    "SignalWireInputChannel": (
        "rasa.core.channels.voice_stream.signalwire",
        "SignalWireInputChannel",
    ),
    "VonageInputChannel": (
        "rasa.core.channels.voice_stream.vonage",
        "VonageInputChannel",
    ),
}

_OPTIONAL_CHANNEL_MODULES: Dict[str, tuple[str, str]] = {
    "FacebookInput": ("rasa.core.channels.facebook", "FacebookInput"),
    "SlackInput": ("rasa.core.channels.slack", "SlackInput"),
    "TelegramInput": ("rasa.core.channels.telegram", "TelegramInput"),
    "TwilioInput": ("rasa.core.channels.twilio", "TwilioInput"),
    "TwilioVoiceInput": (
        "rasa.core.channels.voice_ready.twilio_voice",
        "TwilioVoiceInput",
    ),
    "TwilioMediaStreamsInputChannel": (
        "rasa.core.channels.voice_stream.twilio_media_streams",
        "TwilioMediaStreamsInputChannel",
    ),
    "WebexTeamsInput": ("rasa.core.channels.webexteams", "WebexTeamsInput"),
    "CVGInput": ("rasa.core.channels.vier_cvg", "CVGInput"),
}

_BUILTIN_ORDER = [
    "CmdlineInput",
    "FacebookInput",
    "SlackInput",
    "TelegramInput",
    "TwilioInput",
    "TwilioVoiceInput",
    "BotFrameworkInput",
    "CallbackInput",
    "RestInput",
    "SocketIOInput",
    "WebexTeamsInput",
    "HangoutsInput",
    "AudiocodesInput",
    "CVGInput",
    "JambonzVoiceReadyInput",
    "TwilioMediaStreamsInputChannel",
    "BrowserAudioInputChannel",
    "ChirpInputChannel",
    "JsonAudioInputChannel",
    "WebsocketsInputChannel",
    "GenesysInputChannel",
    "InspectorInputChannel",
    "AudiocodesVoiceInputChannel",
    "JambonzStreamInputChannel",
    "SignalWireInputChannel",
    "VonageInputChannel",
]


def _load_channel(name: str) -> Optional[Type[InputChannel]]:
    if name in _CHANNEL_MODULES:
        module_name, class_name = _CHANNEL_MODULES[name]
        module = importlib.import_module(module_name)
        return getattr(module, class_name)
    if name in _OPTIONAL_CHANNEL_MODULES:
        module_name, class_name = _OPTIONAL_CHANNEL_MODULES[name]
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            return None
        return getattr(module, class_name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _input_channel_classes() -> List[Type[InputChannel]]:
    classes = [_load_channel(name) for name in _BUILTIN_ORDER]
    return [channel for channel in classes if channel is not None]


def _builtin_channels() -> Dict[Text, Type[InputChannel]]:
    return {channel.name(): channel for channel in _input_channel_classes()}


def __dir__() -> List[str]:
    return sorted(set(globals()) | set(__all__))


# Declared for type checkers. The values are built on first access so importing
# this package does not import every channel module.
BUILTIN_CHANNELS: Dict[Text, Type[InputChannel]]
input_channel_classes: List[Type[InputChannel]]


def __getattr__(name: str) -> Any:
    if name == "input_channel_classes":
        value: Any = _input_channel_classes()
    elif name == "BUILTIN_CHANNELS":
        value = _builtin_channels()
    elif name in _CHANNEL_MODULES or name in _OPTIONAL_CHANNEL_MODULES:
        value = _load_channel(name)
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value


__all__ = [
    "BUILTIN_CHANNELS",
    "CollectingOutputChannel",
    "InputChannel",
    "OnNewMessageType",
    "OutputChannel",
    "OutputDeliveryResult",
    "RuntimeAgent",
    "UserMessage",
    "input_channel_classes",
    "requires_basic_auth",
    *_CHANNEL_MODULES,
    *_OPTIONAL_CHANNEL_MODULES,
]
