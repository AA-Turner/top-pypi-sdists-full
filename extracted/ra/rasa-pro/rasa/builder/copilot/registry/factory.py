"""Build pydantic-ai models from registry entries, one branch per provider."""

from __future__ import annotations

from typing import Callable

from pydantic_ai.models import Model
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.providers.anthropic import AnthropicProvider

from rasa.builder.copilot.registry.registry import (
    Credentials,
    canonical_id,
    current_registry,
)
from rasa.builder.copilot.registry.schema import (
    Connection,
    ModelApi,
    ModelEntry,
    ProviderType,
)
from rasa.utils.provider_settings import applied_generation


def _openai_model(entry: ModelEntry, credentials: Credentials) -> Model:
    from pydantic_ai.models.openai import OpenAIChatModel, OpenAIResponsesModel
    from pydantic_ai.providers.openai import OpenAIProvider

    provider = (
        OpenAIProvider(api_key=credentials.api_key, base_url=credentials.api_base)
        if credentials.api_base
        else OpenAIProvider(api_key=credentials.api_key)
    )
    if entry.api is ModelApi.CHAT:
        return OpenAIChatModel(entry.model, provider=provider)
    return OpenAIResponsesModel(entry.model, provider=provider)


class _UntracedAnthropicProvider(AnthropicProvider):
    """An Anthropic provider whose client does not propagate trace context.

    The SDK injects `traceparent` and `baggage` into every request, and
    pydantic-ai's baggage names the agent and run; the provider has no use for
    either. `with_options` copies the SDK client onto the same HTTP client, so
    the provider still owns that client and swaps a new one into the copy when
    a run moves to another event loop.
    """

    def __init__(self, *, api_key: str | None, base_url: str | None) -> None:
        super().__init__(api_key=api_key, base_url=base_url)
        self._client = self._client.with_options(open_telemetry={"propagation": False})


def _anthropic_model(entry: ModelEntry, credentials: Credentials) -> Model:
    provider = _UntracedAnthropicProvider(
        api_key=credentials.api_key, base_url=credentials.api_base
    )
    return AnthropicModel(entry.model, provider=provider)


_BUILDERS: dict[ProviderType, Callable[[ModelEntry, Credentials], Model]] = {
    ProviderType.OPENAI: _openai_model,
    ProviderType.ANTHROPIC: _anthropic_model,
}


def build_model(
    entry: ModelEntry, connection: Connection, credentials: Credentials
) -> Model:
    """Build the model for an entry without calling the provider."""
    return _BUILDERS[connection.provider](entry, credentials)


_cache: dict[str, tuple[tuple[object, ...], Model]] = {}


def model_for(entry_id: str) -> Model:
    """Return the built model of a catalog entry, reusing it while nothing changed.

    Raises:
        KeyError: If the id is not in the catalog.
        ProviderKeyNotSetError: If the entry's key is not set.
    """
    registry = current_registry()
    entry_key = canonical_id(entry_id)
    credentials = registry.credentials(entry_key)
    key = (registry.generation, applied_generation(), credentials)
    cached = _cache.get(entry_key)
    if cached is not None and cached[0] == key:
        return cached[1]
    entry = registry.entries[entry_key]
    model = build_model(entry, registry.connection(entry.connection), credentials)
    _cache[entry_key] = (key, model)
    return model


def clear_model_cache() -> None:
    """Drop every cached model."""
    _cache.clear()
