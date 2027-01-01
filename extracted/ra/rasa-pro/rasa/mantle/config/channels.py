"""Channel configuration for Mantle projects.

Mantle declares its input channels in ``integrations.yml`` under a ``channels:``
key, alongside the other integrations (LLM, MCP servers). This replaces the
CALM v1 ``credentials.yml`` mechanism, which remains in use for v1 projects.

Each entry maps a channel name (a ``BUILTIN_CHANNELS`` short name, or a
``module.path.ClassName`` import path) to its configuration. A bare
``{ enabled: true }`` enables the channel with its defaults; a full config
dict enables it with those keyword arguments;
``enabled: false`` disables a channel without deleting its configuration. The
parsed result matches the shape consumed by :class:`CredentialsConfig`.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Mapping, Optional, Union

import structlog
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from rasa.core.a2a_server.config import A2A_SERVER_KEY
from rasa.core.channels.voice_stream.util import SPEECH_MODEL_CREDENTIAL_KEYS
from rasa.core.constants import RASA_A2A_INPUT_CHANNEL
from rasa.exceptions import ValidationError as RasaValidationError
from rasa.mantle.config.integrations_file import integrations_yaml_path
from rasa.mantle.config.sections import read_integrations_section_node
from rasa.mantle.config.speech_model_group import (
    SpeechSlot,
    resolve_speech_model_group,
)
from rasa.shared.constants import MODEL_GROUPS_CONFIG_KEY
from rasa.shared.exceptions import InvalidConfigException, RasaException
from rasa.shared.project_structure import MANTLE_INTEGRATIONS_FILE
from rasa.shared.providers.model_group_validation import validate_sensitive_credentials
from rasa.shared.utils.io import raise_deprecation_warning
from rasa.shared.utils.yaml import construct_yaml_node

structlogger = structlog.get_logger()

if TYPE_CHECKING:
    from rasa.mantle.config.agent_spec import VoiceSettingsConfig

CHANNELS_KEY = "channels"
ENABLED_KEY = "enabled"


class ChannelConfig(BaseModel):
    """A single channel entry from the ``channels:`` block of integrations.yml."""

    model_config = ConfigDict(frozen=True, extra="allow")

    enabled: bool = True
    asr: Optional[Union[str, Dict[str, Any]]] = Field(
        default=None,
        description=(
            "ASR for this channel. A string is a model group id from "
            "model_groups. A mapping is a legacy engine config with name."
        ),
    )
    tts: Optional[Union[str, Dict[str, Any]]] = Field(
        default=None,
        description=(
            "TTS for this channel. A string is a model group id from "
            "model_groups. A mapping is a legacy engine config with name."
        ),
    )

    def channel_kwargs(self) -> Dict[str, Any]:
        """Return the keys set in integrations.yml, without ``enabled``.

        ``asr`` and ``tts`` are declared fields that default to ``None``. Unset
        fields are left out so a channel that does not configure them, such as
        a text channel, is not passed ``asr=None`` or ``tts=None``.
        """
        return self.model_dump(exclude={ENABLED_KEY}, exclude_unset=True)


def parse_channels(
    raw_channels: Mapping[str, Union[Mapping[str, Any], None]],
) -> Dict[str, Dict[str, Any]]:
    """Convert a raw ``channels:`` mapping into the credentials-config shape.

    Args:
        raw_channels: The ``channels:`` mapping as read from integrations.yml,
            keyed by channel name. Each value is a config mapping, ``{ enabled:
            <bool> }`` shorthand, or ``None`` (enabled with defaults).

    Returns:
        A mapping of enabled channel names to their keyword arguments, with the
        ``enabled`` flag stripped. Disabled channels are omitted.

    Raises:
        RasaException: If an entry is neither a mapping nor ``None``, if its
            ``enabled`` value is not a boolean, or if it names the A2A protocol,
            which is served from the top-level ``a2a_server`` block and is not
            an input channel.
    """
    parsed: Dict[str, Dict[str, Any]] = {}
    for name, raw_config in raw_channels.items():
        if name == RASA_A2A_INPUT_CHANNEL:
            raise RasaException(
                f"'{CHANNELS_KEY}.{RASA_A2A_INPUT_CHANNEL}' in "
                f"'{MANTLE_INTEGRATIONS_FILE}' is not an input channel. Configure the "
                f"inbound A2A server in a top-level '{A2A_SERVER_KEY}' block instead."
            )
        if raw_config is None:
            parsed[name] = {}
            continue
        if not isinstance(raw_config, Mapping):
            raise RasaException(
                f"Channel '{name}' in '{MANTLE_INTEGRATIONS_FILE}' must be a mapping "
                f"or empty, but got '{type(raw_config).__name__}'."
            )
        try:
            channel = ChannelConfig.model_validate(dict(raw_config))
        except ValidationError as error:
            raise RasaException(
                f"Invalid configuration for channel '{name}' in "
                f"'{MANTLE_INTEGRATIONS_FILE}': {error}"
            ) from error
        if not channel.enabled:
            continue
        parsed[name] = channel.channel_kwargs()
    return parsed


def load_integration_channels(
    project_root: Union[str, Path],
) -> Optional[Dict[str, Dict[str, Any]]]:
    """Load channel configuration from a project's ``integrations.yml``.

    Environment variables (``${VAR}``) inside the ``channels:`` block are
    expanded at read time, consistent with ``credentials.yml``. Placeholders
    in other sections of the file are left as written.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        The parsed channels mapping, or ``None`` if the file does not exist or
        does not declare a ``channels:`` block. For Mantle the caller treats
        ``None`` as "no channels" — it never falls back to ``credentials.yml``.
    """
    raw_channels = _integrations_section(
        project_root, CHANNELS_KEY, expand_env_vars=True
    )
    if raw_channels is None:
        return None
    return _channels_from_document({CHANNELS_KEY: raw_channels})


def load_integration_speech_inputs(
    project_root: Union[str, Path],
) -> tuple[Optional[Dict[str, Dict[str, Any]]], list[dict[str, Any]]]:
    """Load channels and model groups from one ``integrations.yml`` read.

    Speech resolution must use this, not a second parse. ``channels:`` is
    expanded. ``model_groups:`` is not, so an unset placeholder in an LLM
    group does not stop channel startup. Speech secrets stay in ``${ENV}``
    form; the speech mapper removes them before they reach a channel.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        Parsed channels (``None`` when the file or ``channels:`` block is
        absent) and the ``model_groups`` list (empty when that block is
        absent).

    Raises:
        RasaException: When ``channels:`` is not a mapping, or when a
            ``model_groups:`` entry is not a mapping. A section that is not a
            list is treated as no groups, matching the shared model-group
            loader. A later reference to a group id fails at lookup.
    """
    groups = _integrations_section(
        project_root,
        MODEL_GROUPS_CONFIG_KEY,
        expand_env_vars=False,
        allow_list=True,
    )
    return load_integration_channels(project_root), _model_groups_from_document(
        {MODEL_GROUPS_CONFIG_KEY: groups if groups is not None else []}
    )


def _integrations_section(
    project_root: Union[str, Path],
    key: str,
    *,
    expand_env_vars: bool,
    allow_list: bool = False,
) -> Any:
    """Return one integrations section, expanding env vars only inside it."""
    section = read_integrations_section_node(project_root, key, allow_list=allow_list)
    if section is None:
        return None
    return construct_yaml_node(
        section,
        expand_env_vars=expand_env_vars,
        filename=integrations_yaml_path(Path(project_root)),
    )


def _get_voice_channel_class(channel_name: str) -> Optional[type]:
    """Return the voice channel class for ``channel_name``.

    A builtin short name is looked up in ``BUILTIN_CHANNELS``. A key that
    contains a dot is imported as ``module.path.ClassName`` and returned when
    that class is a voice input channel, including a subclass of a core voice
    channel. An import that fails, or a class that is not a voice channel,
    returns ``None`` so channel startup still reports that error.

    Imported at call time. The authoring schema imports this module, and that
    import must not load the voice channel registry.

    Args:
        channel_name: Key under ``channels:`` in ``integrations.yml``.

    Returns:
        The channel class when it is a voice input channel, otherwise None.
    """
    from rasa.api.channels.v1.voice_stream.voice_channel.input_channel import (
        VoiceInputChannel,
    )
    from rasa.core.channels import BUILTIN_CHANNELS

    channel_class = BUILTIN_CHANNELS.get(channel_name)
    if channel_class is not None and issubclass(channel_class, VoiceInputChannel):
        return channel_class
    if "." not in channel_name:
        return None
    return _voice_channel_class_from_module_path(channel_name, VoiceInputChannel)


def _voice_channel_class_from_module_path(
    channel_name: str,
    voice_channel_base: type,
) -> Optional[type]:
    """Return a voice channel class imported from ``channel_name``.

    ``channel_name`` is ``module.path.ClassName``. A missing module or
    attribute is not treated as a voice channel.

    Args:
        channel_name: Import path of the channel class.
        voice_channel_base: Voice input channel base the class must subclass.

    Returns:
        The imported class when it is a voice input channel, otherwise None.
    """
    module_name, _, class_name = channel_name.rpartition(".")
    if not module_name or not class_name:
        return None
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        structlogger.debug(
            "mantle.channels.module_path_not_imported",
            channel=channel_name,
        )
        return None
    channel_class = getattr(module, class_name, None)
    if not isinstance(channel_class, type):
        return None
    if not issubclass(channel_class, voice_channel_base):
        return None
    return channel_class


def resolve_voice_channel_speech(
    channels: Mapping[str, Mapping[str, Any]],
    *,
    agent_voice_settings: Optional["VoiceSettingsConfig"] = None,
    model_groups: Optional[list[dict[str, Any]]] = None,
) -> Dict[str, Dict[str, Any]]:
    """Resolve ASR and TTS for each voice channel.

    Precedence for each side is the channel value, then the agent-level model
    group id, then that side's built-in default when the channel defines one.
    Agent-level speech models, background audio, and message pauses fill channel
    settings that are omitted. Channel speech-model settings skip cascaded
    fallbacks.
    A string is a model group id. A mapping that names an engine is kept as
    written, with one deprecation warning, and is not looked up. A built-in
    default is already an engine dict and is not looked up either. A key that
    is a module path uses the same precedence when the imported class is a
    voice input channel. A key that does not import is left unchanged.

    Args:
        channels: Enabled channel kwargs, keyed by channel name.
        agent_voice_settings: Shared settings from the top-level ``voice:`` block.
        model_groups: Group definitions from the same ``integrations.yml``
            read. Empty when that block is absent.

    Returns:
        Channel kwargs with each voice side resolved to a mapping when set.

    Raises:
        RasaException: When a voice channel's speech value is not a string or
            mapping, or when a side still has no engine after those fallbacks.
        InvalidConfigException: When a string does not name a speech model
            group the slot can use, or when an inline mapping sets a literal
            secret or ``api_key_env``.
    """
    merged: Dict[str, Dict[str, Any]] = {}
    for channel_name, channel_kwargs in channels.items():
        channel_class = _get_voice_channel_class(channel_name)
        if channel_class is None:
            merged[channel_name] = dict(channel_kwargs)
            continue
        merged[channel_name] = _resolve_channel_speech(
            channel_name,
            channel_kwargs,
            agent_voice_settings=agent_voice_settings,
            model_groups=model_groups or [],
            speech_defaults=getattr(channel_class, "DEFAULT_SPEECH_CONFIG", None),
        )
    return merged


def _channels_from_document(
    raw: Mapping[str, Any],
) -> Optional[Dict[str, Dict[str, Any]]]:
    """Return parsed channels from an already-loaded integrations document."""
    raw_channels = raw.get(CHANNELS_KEY)
    if raw_channels is None:
        return None
    if not isinstance(raw_channels, Mapping):
        raise RasaException(
            f"'{CHANNELS_KEY}' in '{MANTLE_INTEGRATIONS_FILE}' must be a mapping of "
            f"channel names to their configuration."
        )

    channels = parse_channels(raw_channels)
    structlogger.debug(
        "mantle.channels.loaded_from_integration",
        channel_count=len(channels),
        channel_names=sorted(channels),
    )
    return channels


def _model_groups_from_document(raw: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return ``model_groups`` from an already-loaded integrations document.

    A missing section or a section that is not a list is no groups. Lookup
    fails later when a channel or ``voice:`` names an id. Each list entry
    must be a mapping.
    """
    groups = raw.get(MODEL_GROUPS_CONFIG_KEY)
    if not isinstance(groups, list):
        return []
    parsed: list[dict[str, Any]] = []
    for entry in groups:
        if not isinstance(entry, Mapping):
            raise RasaException(
                f"Each entry in '{MODEL_GROUPS_CONFIG_KEY}' in "
                f"'{MANTLE_INTEGRATIONS_FILE}' must be a mapping."
            )
        parsed.append(dict(entry))
    return parsed


def _resolve_channel_speech(
    channel_name: str,
    channel_kwargs: Mapping[str, Any],
    *,
    agent_voice_settings: Optional["VoiceSettingsConfig"],
    model_groups: list[dict[str, Any]],
    speech_defaults: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Return one voice channel's kwargs with each speech side resolved.

    Precedence for each side is the channel value, then the matching agent
    model group, then that side's built-in default. Speech-model mode skips
    those cascaded fallbacks.
    """
    resolved = dict(channel_kwargs)
    channel_has_speech = any(
        key in resolved for key in (*SPEECH_MODEL_CREDENTIAL_KEYS, "asr", "tts")
    )
    if (
        not channel_has_speech
        and agent_voice_settings is not None
        and isinstance(agent_voice_settings.speech_model, Mapping)
    ):
        resolved["speech_model"] = dict(agent_voice_settings.speech_model)

    if agent_voice_settings is not None:
        for key, value in (
            ("background_audio", agent_voice_settings.background_audio),
            ("pause_after_filler", agent_voice_settings.pause_after_filler),
            ("pause_between_messages", agent_voice_settings.pause_between_messages),
        ):
            if key not in resolved and value is not None:
                resolved[key] = dict(value) if isinstance(value, Mapping) else value

    has_speech_model = any(key in resolved for key in SPEECH_MODEL_CREDENTIAL_KEYS)
    agent_groups = {
        "asr": agent_voice_settings.asr if agent_voice_settings is not None else "",
        "tts": agent_voice_settings.tts if agent_voice_settings is not None else "",
    }
    sides: tuple[SpeechSlot, ...] = ("asr", "tts")
    for side in sides:
        chosen = _speech_side_from_channel(
            resolved.get(side), channel_name, side, model_groups
        )
        if chosen is None and not has_speech_model:
            chosen = _engine_from_group_id(agent_groups[side], side, model_groups)
        if chosen is None and not has_speech_model:
            chosen = _copy_speech_default(speech_defaults, side)
        if chosen is None:
            resolved.pop(side, None)
        else:
            resolved[side] = chosen
    if has_speech_model:
        return resolved
    missing = [
        side for side in ("asr", "tts") if not _has_engine_name(resolved.get(side))
    ]
    if missing:
        missing_sides = ", ".join(missing)
        raise RasaException(
            f"Channel '{channel_name}' is missing {missing_sides}. "
            "Set each missing side on the channel in integrations.yml, "
            "or set voice.asr and voice.tts in agent.yml."
        )
    return resolved


def _speech_side_from_channel(
    value: Any,
    channel_name: str,
    side: SpeechSlot,
    model_groups: list[dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Return the channel's own speech config, or None when that side is unset."""
    if value is None:
        return None
    if isinstance(value, str):
        return _engine_from_group_id(value, side, model_groups)
    if isinstance(value, dict):
        copied = dict(value)
        _reject_literal_speech_credentials(copied, channel_name, side)
        if _has_engine_name(copied):
            _warn_legacy_speech_mapping(channel_name, side)
        return copied
    raise RasaException(
        f"Channel '{channel_name}' {side} must be a model group id or a mapping."
    )


def _reject_literal_speech_credentials(
    config: Mapping[str, Any],
    channel_name: str,
    side: SpeechSlot,
) -> None:
    """Reject ``api_key_env`` and literal secrets on an inline speech mapping.

    The same rule as a model group: a sensitive value must be exactly
    ``${ENV_VAR_NAME}``. The error names the channel and does not include the
    configured value.
    """
    if "api_key_env" in config:
        raise InvalidConfigException(
            f"Channel '{channel_name}' {side} uses 'api_key_env', "
            "which is no longer supported. Replace it with "
            "'api_key: ${ENV_VAR_NAME}'."
        )
    try:
        validate_sensitive_credentials(config, where=f"channel '{channel_name}' {side}")
    except RasaValidationError as error:
        raise InvalidConfigException(error.info) from error


def _warn_legacy_speech_mapping(channel_name: str, side: SpeechSlot) -> None:
    """Warn that an inline engine mapping is a temporary shape."""
    raise_deprecation_warning(
        f"Channel '{channel_name}' {side} is a legacy engine mapping. "
        f"Declare a model group in '{MANTLE_INTEGRATIONS_FILE}' and set "
        f"{side} to that group's id."
    )


def _copy_speech_default(
    speech_defaults: Optional[Mapping[str, Any]],
    side: str,
) -> Optional[Dict[str, Any]]:
    """Return a copy of one side's built-in speech config, if it names an engine."""
    if not isinstance(speech_defaults, Mapping):
        return None
    default_side = speech_defaults.get(side)
    if not _has_engine_name(default_side):
        return None
    return dict(default_side)


def _engine_from_group_id(
    group_id: str,
    side: SpeechSlot,
    model_groups: list[dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Resolve a model group id, or return None when the id is blank."""
    if not group_id.strip():
        return None
    return resolve_speech_model_group(group_id, model_groups, slot=side)


def _has_engine_name(config: Any) -> bool:
    """Check whether a speech config selects an engine via ``provider`` or ``name``."""
    if not isinstance(config, dict):
        return False
    for key in ("provider", "name"):
        value = config.get(key)
        if isinstance(value, str) and value.strip():
            return True
    return False
