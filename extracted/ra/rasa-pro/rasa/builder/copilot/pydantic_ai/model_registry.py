"""Copilot model lookups for the agent, thin wrappers over the model registry.

The registry (`rasa.builder.copilot.registry`) holds the catalog, the menu and
the component assignments. These helpers keep the call shapes the agent and
the routes already use.
"""

from __future__ import annotations

from typing import Any

from pydantic_ai.models import Model
from pydantic_ai.settings import ModelSettings

from rasa.builder.copilot.pydantic_ai.types import ThinkingPref
from rasa.builder.copilot.registry import canonical_id, current_registry
from rasa.builder.copilot.registry import model_settings as family_settings
from rasa.builder.copilot.registry.factory import model_for


def supports_reasoning(model_id: str) -> bool:
    """Return whether reasoning can be requested for the given model."""
    entry = current_registry().entry(model_id)
    return entry is not None and entry.supports_reasoning


def list_models(default_model_id: str | None = None) -> list[dict[str, Any]]:
    """Return the model-picker menu as JSON-serializable dicts, in menu order.

    This is what `GET /api/copilot/v2/models` serves. `default_model_id` is
    canonicalized before comparison; when it is `None` or off the menu, no
    entry is marked as default.
    """
    registry = current_registry()
    default_id = canonical_id(default_model_id) if default_model_id else None
    menu = []
    for entry in registry.menu_entries():
        availability = registry.availability(entry.id)
        menu.append(
            {
                "id": entry.id,
                "label": entry.label,
                "provider": registry.connection(entry.connection).provider.value,
                "supportsReasoning": entry.supports_reasoning,
                "default": canonical_id(entry.id) == default_id,
                "available": availability.available,
                "unavailableReason": availability.reason,
            }
        )
    return menu


def validate_model(model_id: str) -> str:
    """Return `model_id` if it is on the menu, else raise `ValueError`.

    Guards the client-supplied id so a request can only pick a vetted model.
    """
    registry = current_registry()
    if not registry.on_menu(model_id):
        allowed = ", ".join(sorted(registry.menu))
        raise ValueError(f"Unsupported model '{model_id}'. Allowed models: {allowed}.")
    return model_id


def resolve_model(model_id: str) -> Model | str:
    """Return what `Agent` should run for this id.

    Catalog entries, under any alias, get their cached model, built by the
    registry factory from the entry's connection. Unknown ids pass through as
    the string, so pydantic-ai's own ids such as `test` keep working.

    Raises:
        ProviderKeyNotSetError: If a variable the model's connection names is
            not set.
    """
    entry = current_registry().entry(model_id)
    if entry is None:
        return model_id
    return model_for(entry.id)


def build_model_settings(model_id: str, thinking: ThinkingPref) -> ModelSettings | None:
    """Build the provider settings for one run, or `None` for an unknown id."""
    entry = current_registry().entry(model_id)
    if entry is None:
        return None
    return family_settings.build_model_settings(entry, thinking)
