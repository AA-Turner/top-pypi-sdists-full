"""Resolve the API key an ASR or TTS engine sends to its provider."""

from __future__ import annotations

import os
import re
from http import HTTPStatus
from typing import Optional

from rasa.shared.constants import SECRET_DATA_FORMAT_PATTERN
from rasa.shared.exceptions import ConnectionException, InvalidConfigException
from rasa.shared.utils.io import raise_warning

# HTTP statuses with which providers reject the API key. Some answer 403 rather
# than 401 for a key that is wrong rather than missing.
REJECTED_API_KEY_STATUSES = frozenset({HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN})


def warn_if_speech_api_key_missing(
    api_key: Optional[str],
    default_env_var: str,
    component_name: str,
) -> None:
    """Warn when the engine has no key it can send.

    Args:
        api_key: Value from the engine config. Empty means unset.
        default_env_var: Environment variable used when ``api_key`` is omitted.
        component_name: Engine name included in the warning.
    """
    resolved, detail = _lookup_speech_api_key(api_key, default_env_var)
    if resolved or detail is None:
        return
    raise_warning(f"{component_name} {detail}")


def require_speech_api_key(
    api_key: Optional[str],
    default_env_var: str,
    component_name: str,
) -> str:
    """Return the key to send, or raise when it cannot be resolved.

    A configured ``api_key`` wins over ``default_env_var``. It must be
    ``${ENV}``, which is read from the environment. A literal value is rejected.

    Args:
        api_key: Value from the engine config. Empty means unset.
        default_env_var: Environment variable used when ``api_key`` is omitted.
        component_name: Engine name included in the error.

    Returns:
        The key. Callers must not log it.

    Raises:
        ConnectionException: When neither source resolves. The message names
            the environment variable, not the key.
        InvalidConfigException: When ``api_key`` is set and is not ``${ENV}``.
            The message does not include the configured value.
    """
    resolved, detail = _lookup_speech_api_key(api_key, default_env_var)
    if resolved:
        return resolved
    if detail is None:
        detail = f"has no API key. Set api_key or {default_env_var}."
    raise ConnectionException(f"{component_name} {detail}")


def speech_api_key_env_var(
    api_key: Optional[str], default_env_var: str
) -> Optional[str]:
    """Return the environment variable the engine reads its key from.

    A configured ``api_key`` (``${ENV}``) wins over ``default_env_var``, as in
    ``require_speech_api_key``. Use it to tell the user which variable to
    check when the provider rejects the key; it never returns the key itself.

    Args:
        api_key: Value from the engine config. Empty means unset.
        default_env_var: Environment variable used when ``api_key`` is omitted.

    Returns:
        The variable's name, or None when the engine names none.
    """
    return _env_var_name(api_key) or default_env_var or None


def _lookup_speech_api_key(
    api_key: Optional[str],
    default_env_var: str,
) -> tuple[Optional[str], Optional[str]]:
    """Return the key and the failure detail when it is missing.

    The detail is None when a key was resolved. It is also None when no
    variable was configured, so a warning has nothing to name. ``require``
    still raises in that case.

    Args:
        api_key: Value from the engine config. Empty means unset.
        default_env_var: Environment variable used when ``api_key`` is omitted.

    Returns:
        The key and a detail string that does not include the component name.
        The key is a secret and must not be logged.

    Raises:
        InvalidConfigException: When ``api_key`` is set and is not ``${ENV}``.
            The message does not include the configured value.
    """
    env_var_name = _env_var_name(api_key)
    if env_var_name is not None:
        # An explicit environment variable that is unset must not fall back to the
        # default variable, or a typo silently uses another key.
        value = os.environ.get(env_var_name) or None
        if value:
            return value, None
        return None, f"api_key environment variable '{env_var_name}' is not set."
    if isinstance(api_key, str) and api_key.strip():
        raise InvalidConfigException(
            "api_key must be set as ${ENV_VAR_NAME}, not as a literal value."
        )
    if not default_env_var:
        return None, None
    value = os.environ.get(default_env_var) or None
    if value:
        return value, None
    return None, f"has no API key. Set api_key or {default_env_var}."


def _env_var_name(api_key: Optional[str]) -> Optional[str]:
    """Return the env var named by ``${ENV}``, or None when it is not one."""
    if not isinstance(api_key, str):
        return None
    match = re.fullmatch(SECRET_DATA_FORMAT_PATTERN, api_key.strip())
    if match is None:
        return None
    return match.group(1)
