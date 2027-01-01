"""Map a speech model group to the engine dict a voice channel already uses.

The mapper does not open a provider connection. It checks that the group's one
model is a config the engine for that slot accepts.
"""

from __future__ import annotations

import warnings
from typing import Any, Callable, Literal, Mapping, get_args

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from rasa.exceptions import ValidationError
from rasa.shared.constants import (
    MODEL_GROUP_ID_CONFIG_KEY,
    MODELS_CONFIG_KEY,
)
from rasa.shared.exceptions import InvalidConfigException
from rasa.shared.providers.model_group_validation import (
    validate_model_group_credentials,
)
from rasa.shared.utils.common import format_validation_error

SpeechSlot = Literal["asr", "tts"]


def resolve_speech_model_group(
    group_id: str,
    model_groups: list[dict[str, Any]],
    *,
    slot: SpeechSlot,
) -> dict[str, Any]:
    """Resolve ``group_id`` to the engine dict for ``slot``.

    The returned dict is the group's single model, with ``provider`` set to
    the engine id. ``provider: deepgram`` stays on Nova. Flux requires
    ``provider: deepgram_flux``.

    Args:
        group_id: Model group id. Leading and trailing whitespace is ignored.
        model_groups: Group definitions the caller already loaded.
        slot: ``asr`` or ``tts``. Selects which engine config is applied.

    Returns:
        Engine settings the voice channel already passes to ``from_config_dict``,
        including ``provider``. ``api_key`` is included when the group set one.

    Raises:
        InvalidConfigException: When the id cannot be resolved, the group does
            not list exactly one model, credentials are invalid, the provider
            is unsupported, or the model fails that slot's engine config.
            Messages name the group id and the slot, and do not include secret
            values.
    """
    # Imported here. The shared lookup pulls in the LLM client module, and
    # loading this module must stay free of that stack.
    from rasa.mantle.config.model_group_lookup import resolve_named_model_group

    group = resolve_named_model_group(
        group_id,
        model_groups,
        part=f"speech model group for '{slot}'",
    )
    resolved_id = str(group[MODEL_GROUP_ID_CONFIG_KEY])
    models = group.get(MODELS_CONFIG_KEY)
    if not isinstance(models, list) or not models:
        raise InvalidConfigException(
            f"Speech model group '{resolved_id}' for '{slot}' must list at least "
            "one model."
        )
    if len(models) != 1:
        raise InvalidConfigException(
            f"Speech model group '{resolved_id}' for '{slot}' must list exactly "
            "one model."
        )
    _check_credentials(group, resolved_id, slot)
    return _engine_dict(models[0], resolved_id, slot)


def speech_slot_for_model_group(
    group_id: str,
    model_groups: list[dict[str, Any]],
) -> SpeechSlot | None:
    """Return ``asr`` or ``tts`` when the group is a config for that slot.

    An LLM group fails both slots. Callers use that to refuse a speech group
    where an LLM client is required. Engine deprecation warnings are ignored:
    this only classifies the group.
    """
    for slot in ("asr", "tts"):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", FutureWarning)
                resolve_speech_model_group(group_id, model_groups, slot=slot)
        except InvalidConfigException:
            continue
        return slot
    return None


def reject_speech_model_group_as_llm(
    group_id: str,
    group: Mapping[str, Any],
    *,
    where: str,
) -> None:
    """Raise when ``group`` is a speech config used where an LLM is required."""
    if speech_slot_for_model_group(group_id, [dict(group)]) is None:
        return
    raise InvalidConfigException(
        f"{where} is a speech model group and cannot be used as an LLM."
    )


def _engine_dict(model: Any, group_id: str, slot: SpeechSlot) -> dict[str, Any]:
    """Return the channel engine dict for one model, or reject it for ``slot``."""
    from rasa.core.channels.voice_stream.asr.asr_engine import ASRConfigError

    if not isinstance(model, Mapping):
        raise InvalidConfigException(
            f"Speech model group '{group_id}' for '{slot}' has a model entry "
            "that is not a mapping."
        )
    provider = model.get("provider")
    if not isinstance(provider, str) or not provider.strip():
        raise InvalidConfigException(
            f"Speech model group '{group_id}' for '{slot}' is missing a provider."
        )
    provider = provider.strip().lower()
    settings = {key: value for key, value in model.items() if key != "provider"}
    # Engine configs allow unknown fields so an older channel mapping still
    # loads. A model group has to fail, including unknown keys inside
    # ``language_map``.
    try:
        _config_class(provider, slot).model_validate(settings, extra="forbid")
    except InvalidConfigException as error:
        raise InvalidConfigException(
            f"Speech model group '{group_id}' cannot be used as {slot}. {error}"
        ) from error
    except (PydanticValidationError, ASRConfigError) as error:
        raise InvalidConfigException(
            f"Speech model group '{group_id}' cannot be used as {slot}. "
            f"{_validation_detail(error)}"
        ) from error
    return {"provider": provider, **settings}


def _check_credentials(
    group: Mapping[str, Any], group_id: str, slot: SpeechSlot
) -> None:
    """Reject ``api_key_env`` and literal secrets on this group."""
    try:
        validate_model_group_credentials([dict(group)])
    except ValidationError as error:
        raise InvalidConfigException(
            f"Speech model group '{group_id}' for '{slot}' has invalid "
            f"credentials. {error.info}"
        ) from error


def _builtin_engines(slot: SpeechSlot) -> Mapping[str, Callable[..., type]]:
    """Return the built-in engine registry for ``slot``.

    Imported here so loading this module does not import the voice stack.
    """
    if slot == "asr":
        from rasa.core.channels.voice_stream.asr import BUILT_IN_ASR_ENGINES

        return BUILT_IN_ASR_ENGINES

    from rasa.api.voice.tts._builtins import BUILT_IN_TTS_ENGINES

    return BUILT_IN_TTS_ENGINES


def _engine_class(engine_name: str, slot: SpeechSlot) -> type | None:
    """Return the built-in engine class for ``engine_name`` on ``slot``.

    Raises:
        InvalidConfigException: When loading the engine fails because an
            optional dependency is missing (``ImportError``). Callers that
            classify groups treat that as "not this slot".
    """
    loader = _builtin_engines(slot).get(engine_name)
    if loader is None:
        return None
    try:
        return loader()
    except ImportError as error:
        raise InvalidConfigException(
            f"Speech model group engine '{engine_name}' cannot be used as {slot}."
        ) from error


def _config_class(engine_name: str, slot: SpeechSlot) -> type[BaseModel]:
    """Return the engine config model for ``engine_name`` on ``slot``."""
    engine_cls = _engine_class(engine_name, slot)
    config_class = _config_model(engine_cls) if engine_cls is not None else None
    if config_class is None:
        raise InvalidConfigException(
            f"Speech model group engine '{engine_name}' cannot be used as {slot}."
        )
    return config_class


def _config_model(engine_cls: type) -> type[BaseModel] | None:
    """Return the config model declared as the engine class's type parameter."""
    for base in getattr(engine_cls, "__orig_bases__", ()):
        for parameter in get_args(base):
            if isinstance(parameter, type) and issubclass(parameter, BaseModel):
                return parameter
    return None


def _validation_detail(error: Exception) -> str:
    """Return a validation message that omits submitted values."""
    if isinstance(error, PydanticValidationError):
        return format_validation_error(error, "model") or "invalid engine configuration"
    return str(error)
