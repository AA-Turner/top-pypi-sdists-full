"""The provider key the builder's own LLM calls use, read on every call.

Every caller asks here instead of reading the environment or keeping a client
for the life of the process, so a key or an OpenAI base URL that changes in the
process environment is used from the next call on, and the variable names live
in one place.
"""

from __future__ import annotations

import os
from typing import NamedTuple, Optional

import httpx
import openai

from rasa.shared.constants import (
    ANTHROPIC_PROVIDER,
    OPENAI_API_KEY_ENV_VAR,
    OPENAI_PROVIDER,
)

_OPENAI_BASE_URL_ENV_VAR = "OPENAI_BASE_URL"
_OPENAI_DEFAULT_BASE_URL = "https://api.openai.com/v1"

_KEY_ENV_VARS = {
    OPENAI_PROVIDER: OPENAI_API_KEY_ENV_VAR,
    ANTHROPIC_PROVIDER: "ANTHROPIC_API_KEY",
}


class ProviderKey(NamedTuple):
    """A provider's key as it is in the environment right now."""

    env_var: str
    value: Optional[str]

    @property
    def is_set(self) -> bool:
        """Whether the key is there and not blank."""
        return self.value is not None and self.value.strip() != ""


class ProviderKeyNotSetError(Exception):
    """A call needs a provider key that is not set."""


def provider_key(provider: str) -> ProviderKey:
    """Return the current key of ``provider`` and the variable that holds it.

    Args:
        provider: ``"openai"`` or ``"anthropic"``.

    Raises:
        KeyError: If the builder does not call this provider.
    """
    env_var = _KEY_ENV_VARS[provider]
    return ProviderKey(env_var=env_var, value=os.environ.get(env_var))


def require_provider_key(provider: str) -> str:
    """Return the current key of ``provider``.

    Args:
        provider: ``"openai"`` or ``"anthropic"``.

    Raises:
        KeyError: If the builder does not call this provider.
        ProviderKeyNotSetError: If the key is missing or blank.
    """
    key = provider_key(provider)
    if key.value is None or not key.is_set:
        raise ProviderKeyNotSetError(
            f"No API key is set for the {provider} provider ({key.env_var}), "
            f"so its models cannot be called."
        )
    return key.value


def openai_client_for_current_key(
    cached: Optional[openai.AsyncOpenAI] = None,
) -> openai.AsyncOpenAI:
    """Return an OpenAI client that holds the current key and base URL.

    Args:
        cached: The client the caller got last time. It is returned again while
            the key and the base URL are unchanged, so its connections are
            reused.

    Raises:
        openai.OpenAIError: If no key is set.
    """
    key = provider_key(OPENAI_PROVIDER).value
    if (
        cached is not None
        and cached.api_key == key
        and _same_url(str(cached.base_url), _openai_base_url())
    ):
        return cached
    return openai.AsyncOpenAI(api_key=key)


def _openai_base_url() -> str:
    """Return the base URL a new OpenAI client would use right now."""
    return os.environ.get(_OPENAI_BASE_URL_ENV_VAR) or _OPENAI_DEFAULT_BASE_URL


def _same_url(first: str, second: str) -> bool:
    """Compare two URLs the way the OpenAI client stores its base URL."""
    return _normalized_url(first) == _normalized_url(second)


def _normalized_url(url: str) -> str:
    # httpx lowercases the host and drops the scheme's default port.
    return str(httpx.URL(url)).rstrip("/")
