"""Shared validation for model-group configuration."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Mapping, Optional

from rasa.exceptions import ValidationError
from rasa.shared.constants import (
    MODEL_GROUP_ID_CONFIG_KEY,
    MODELS_CONFIG_KEY,
    SECRET_DATA_FORMAT_PATTERN,
    SENSITIVE_DATA,
)

_API_KEY_ENV_CONFIG_KEY = "api_key_env"
_API_KEY_ENV_MIGRATION = (
    "which is no longer supported. Replace it with 'api_key: ${ENV_VAR_NAME}'."
)


def validate_model_group_credentials(
    model_groups: List[Dict[str, Any]],
) -> None:
    """Validate that model-group credentials use environment variables.

    Rejects the removed ``api_key_env`` key and requires every present
    :data:`~rasa.shared.constants.SENSITIVE_DATA` value to be exactly
    ``${ENV_VAR_NAME}``. Nested mappings (for example Azure ``oauth``) are
    checked with the same rule.

    Raises:
        ValidationError: When a model entry is not a mapping, still uses
            ``api_key_env``, or stores a sensitive value that is not exactly
            ``${ENV_VAR_NAME}``. Error messages never include the configured
            secret value.
    """
    for model_group in model_groups:
        model_group_id = model_group[MODEL_GROUP_ID_CONFIG_KEY]
        for model_config in model_group[MODELS_CONFIG_KEY]:
            if not isinstance(model_config, Mapping):
                raise ValidationError(
                    code=(
                        "engine.validation."
                        "validate_model_group_configuration_setup."
                        "model_entry_must_be_mapping"
                    ),
                    event_info=(
                        f"Each entry under 'models' in model group "
                        f"'{model_group_id}' must be a mapping of provider "
                        f"settings."
                    ),
                    model_group_id=model_group_id,
                )
            if _API_KEY_ENV_CONFIG_KEY in model_config:
                raise ValidationError(
                    code=(
                        "engine.validation."
                        "validate_model_group_configuration_setup."
                        "api_key_env_not_supported"
                    ),
                    event_info=(
                        f"Model group '{model_group_id}' uses "
                        f"'{_API_KEY_ENV_CONFIG_KEY}', {_API_KEY_ENV_MIGRATION}"
                    ),
                    key=_API_KEY_ENV_CONFIG_KEY,
                    model_group_id=model_group_id,
                )
            validate_sensitive_credentials(
                model_config,
                where=f"model group '{model_group_id}'",
                model_group_id=model_group_id,
            )


def validate_sensitive_credentials(
    config: Mapping[str, Any],
    *,
    where: str,
    model_group_id: Optional[str] = None,
) -> None:
    """Reject sensitive values that are not exactly ``${ENV_VAR_NAME}``.

    Nested mappings are checked with the same rule.

    Args:
        config: One model entry or one channel speech mapping.
        where: Location named in the error, such as ``model group 'main'``.
        model_group_id: Model group id stored on the error when this mapping
            belongs to one.

    Raises:
        ValidationError: When a sensitive value is a literal, malformed, or
            not a string. The message names ``where`` and not the value.
    """
    context: dict[str, str] = {}
    if model_group_id is not None:
        context["model_group_id"] = model_group_id
    for key, value in _iter_sensitive_items(config):
        if isinstance(value, str):
            if not re.fullmatch(SECRET_DATA_FORMAT_PATTERN, value):
                raise ValidationError(
                    code=(
                        "engine.validation."
                        "validate_model_group_configuration_setup."
                        "sensitive_key_string_value_must_be_set_as_env_var"
                    ),
                    event_info=(
                        f"You defined the '{key}' in {where} as a "
                        f"string. The '{key}' must be set as an "
                        f"environment variable. Please update your config."
                    ),
                    key=key,
                    **context,
                )
            continue
        raise ValidationError(
            code=(
                "engine.validation."
                "validate_model_group_configuration_setup."
                "sensitive_key_must_be_set_as_env_var"
            ),
            event_info=(
                f"You should define the '{key}' in {where} using the "
                "environment variable syntax - "
                "${ENV_VARIABLE_NAME}. Please update your config."
            ),
            key=key,
            **context,
        )


def credential_env_names(config: Mapping[str, Any]) -> list[str]:
    """Return ``${ENV}`` names used for sensitive keys, including nested maps.

    Args:
        config: One model entry, or a mapping nested inside it.

    Returns:
        Environment variable names in the order the sensitive-key walk finds
        them. Values that are not exactly ``${ENV_VAR_NAME}`` are skipped.
    """
    names: list[str] = []
    for _key, value in _iter_sensitive_items(config):
        if not isinstance(value, str):
            continue
        match = re.fullmatch(SECRET_DATA_FORMAT_PATTERN, value)
        if match:
            names.append(match.group(1))
    return names


def _iter_sensitive_items(config: Mapping[str, Any]) -> list[tuple[Any, Any]]:
    """Return sensitive key/value pairs, including mappings nested inside."""
    found: list[tuple[Any, Any]] = []
    pending: list[tuple[Any, Any]] = list(config.items())
    while pending:
        key, value = pending.pop()
        if isinstance(value, Mapping):
            pending.extend(value.items())
            continue
        if key in SENSITIVE_DATA:
            found.append((key, value))
    return found
