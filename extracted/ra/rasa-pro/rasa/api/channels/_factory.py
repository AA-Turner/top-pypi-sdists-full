"""Create Mantle input channels from a type key or import path.

The leading underscore marks this module as private. Customers subclass
``InputChannel`` from the published channels API package. Rasa loads channels
through this module.

Short names resolve to a builtin. Connectors a builder can subclass live in
the current published version. Connectors that are not a customization surface
live in ``rasa.core.channels`` and still load by short name. A custom class may
subclass the current or previous version; ``prepare_instance`` wraps a previous
version so callers receive the current interface.
"""

from __future__ import annotations

import importlib
from typing import Any

import structlog

from rasa.api._class_resolution import (
    import_version_base,
    import_version_module,
    reject_compatibility_bases,
    require_implemented,
    require_published_version,
    resolve_integration_class,
)
from rasa.api.versioning import current_version, prepare_instance
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()


def _version_base(version: str | None = None) -> Any:
    return import_version_base("channels", version=version)


def _version_submodule(version: str, name: str) -> Any:
    return import_version_module("channels", name, version=version)


# Module path under the published package, then the input channel class.
# The short name is ``Class.name()``, which is what ``integrations.yml`` uses.
# Optional connectors are skipped when their extra is not installed.
_BUILTIN_CHANNEL_CLASSES: tuple[tuple[str, str], ...] = (
    ("rest", "RestInput"),
    ("socketio", "SocketIOInput"),
    ("botframework", "BotFrameworkInput"),
    ("hangouts", "HangoutsInput"),
    ("slack", "SlackInput"),
    ("telegram", "TelegramInput"),
    ("facebook", "FacebookInput"),
    ("twilio", "TwilioInput"),
    ("webexteams", "WebexTeamsInput"),
    ("vier_cvg", "CVGInput"),
    ("voice_ready.twilio_voice", "TwilioVoiceInput"),
    ("voice_ready.jambonz", "JambonzVoiceReadyInput"),
    ("voice_ready.audiocodes", "AudiocodesInput"),
    ("voice_stream.chirp", "ChirpInputChannel"),
    ("voice_stream.genesys", "GenesysInputChannel"),
    ("voice_stream.audiocodes", "AudiocodesVoiceInputChannel"),
    ("voice_stream.jambonz", "JambonzStreamInputChannel"),
    ("voice_stream.signalwire", "SignalWireInputChannel"),
    ("voice_stream.vonage", "VonageInputChannel"),
    ("voice_stream.twilio_media_streams", "TwilioMediaStreamsInputChannel"),
)

# Builtins that are not a customization surface. They load by short name and
# stay rejected when a config names their ``rasa.core.channels`` import path.
_INTERNAL_CHANNEL_CLASSES: tuple[tuple[str, str], ...] = (
    ("rasa.core.channels.callback", "CallbackInput"),
    ("rasa.core.channels.console", "CmdlineInput"),
    ("rasa.core.channels.voice_stream.browser_audio", "BrowserAudioInputChannel"),
    ("rasa.core.channels.voice_stream.json_audio", "JsonAudioInputChannel"),
    ("rasa.core.channels.voice_stream.websockets", "WebsocketsInputChannel"),
)


def builtin_types(version: str | None = None) -> dict[str, type]:
    """Map builtin short names to input channel classes for ``version``."""
    resolved = version or current_version("channels")
    mapping: dict[str, type] = {}
    for module_name, class_name in _BUILTIN_CHANNEL_CLASSES:
        try:
            module = _version_submodule(resolved, module_name)
        except ImportError:
            continue
        channel_cls = getattr(module, class_name)
        mapping[channel_cls.name()] = channel_cls
    for module_name, class_name in _INTERNAL_CHANNEL_CLASSES:
        module = importlib.import_module(module_name)
        channel_cls = getattr(module, class_name)
        mapping[channel_cls.name()] = channel_cls
    return mapping


BUILTIN_TYPES = builtin_types()


def create_input_channel(
    config_type: str,
    settings: Any = None,
) -> Any:
    """Instantiate a Mantle input channel and normalize it to the current API.

    ``config_type`` is a builtin short name (``rest``, ``twilio``, ``slack``,
    and the other connectors) or a ``module.path.ClassName`` import path.
    Short names such as ``callback`` load an internal channel. A custom class
    subclasses ``InputChannel`` or a published builtin such as ``RestInput``
    or ``TwilioInput``.

    When ``settings`` is provided, ``connect`` is called after preparation so a
    YAML ``channels:`` entry can load and run in one step.
    """
    structlogger.debug(
        "rasa.api.channels.create_input_channel", config_type=config_type
    )
    base = _version_base()
    channel_cls = resolve_input_channel_class(config_type)
    _validate_input_channel_class(
        channel_cls,
        config_type,
        allow_internal=_is_internal_short_name(config_type, channel_cls),
    )
    prepared = prepare_instance(channel_cls(), "channels")
    if not isinstance(prepared, base.InputChannel):
        raise RasaException(
            f"Prepared input channel must implement InputChannel, "
            f"got {type(prepared)!r}."
        )
    if settings is not None:
        prepared.connect(settings)
    return prepared


def resolve_input_channel_class(config_type: str) -> type:
    """Resolve a builtin name or import path to an input channel class."""
    return resolve_integration_class(
        config_type,
        kind="input channel",
        load_builtins=lambda: BUILTIN_TYPES,
        validate=_validate_input_channel_class,
    )


def _is_internal_short_name(config_type: str, channel_cls: type) -> bool:
    """Return whether ``config_type`` names an internal builtin.

    An import path of the same class stays a customer request and is rejected.
    """
    if "." in config_type:
        return False
    builtin = BUILTIN_TYPES.get(config_type.lower())
    return builtin is channel_cls and channel_cls.__module__.startswith(
        "rasa.core.channels."
    )


def _validate_input_channel_class(
    channel_cls: type,
    config_type: str,
    *,
    allow_internal: bool = False,
) -> None:
    """Validate a channel contract before running customer construction code."""
    resolved = require_published_version(
        channel_cls,
        "channels",
        message=f"{config_type} must be a subclass of InputChannel.",
    )
    input_base = _version_base(resolved.version).InputChannel
    if not issubclass(channel_cls, input_base):
        raise RasaException(f"{config_type} must be a subclass of InputChannel.")

    if not allow_internal:
        reject_compatibility_bases(
            channel_cls, resolved, config_type=config_type, contract="InputChannel"
        )
    require_implemented(channel_cls, input_base, ("connect",), config_type=config_type)
    if not _implements_channel_routes(channel_cls, input_base):
        raise RasaException(f"{config_type} must implement blueprint().")


def _implements_channel_routes(channel_cls: type, input_base: Any) -> bool:
    """Return whether ``channel_cls`` can register HTTP/WebSocket routes.

    Published channels override ``blueprint(on_new_message)``. Voice-stream
    builtins register through the host ``conversation_blueprint`` hook instead;
    ``register()`` prefers that when present. The compatibility
    ``rasa.core.channels.channel.InputChannel`` no-op does not count.
    """
    if getattr(channel_cls, "blueprint", None) is not input_base.blueprint:
        return True

    for base in channel_cls.__mro__:
        if base is input_base or base is object:
            break
        if "conversation_blueprint" not in base.__dict__:
            continue
        if (
            base.__module__ == "rasa.core.channels.channel"
            and base.__name__ == "InputChannel"
        ):
            continue
        return True
    return False
