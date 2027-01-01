"""The merged model registry: built-in defaults < operator file < pushed set."""

from __future__ import annotations

import importlib.resources
import os
import re
import threading
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import NamedTuple

import structlog
import yaml  # type: ignore[import-untyped]

from rasa.builder.copilot.registry.schema import (
    ComponentId,
    Connection,
    ModelEntry,
    RegistryConfigError,
    RegistrySettings,
    parse_settings,
)
from rasa.builder.provider_key import ProviderKeyNotSetError

structlogger = structlog.get_logger()

_DEFAULTS_FILE = "defaults.yml"
MODELS_FILE_ENV_VAR = "COPILOT_MODELS_FILE"
_REFERENCE = re.compile(r"^\$\{([A-Za-z_][A-Za-z0-9_]*)\}$")

# Legacy OpenAI prefixes that name the same logical model as `openai:`.
_LEGACY_ALIASES = {"openai-chat": "openai", "openai-responses": "openai"}

# Providers that take a `deployment`; none until Azure lands.
_DEPLOYMENT_PROVIDERS: frozenset[str] = frozenset()


def canonical_id(model_id: str) -> str:
    """Fold a legacy alias onto its canonical id (`openai-chat:x` -> `openai:x`)."""
    provider, sep, name = model_id.partition(":")
    if not sep:
        return model_id
    return f"{_LEGACY_ALIASES.get(provider, provider)}:{name}"


def load_defaults() -> RegistrySettings:
    """Return the built-in layer."""
    text = importlib.resources.files(__package__).joinpath(_DEFAULTS_FILE).read_text()
    return parse_settings(yaml.safe_load(text), "built-in defaults")


class Credentials(NamedTuple):
    """Credential values of one connection, read from the environment now."""

    api_key: str | None
    api_base: str | None


class Availability(NamedTuple):
    """Whether an entry can be called, and why not."""

    available: bool
    reason: str | None = None


def _env_var(reference: str | None) -> str | None:
    match = _REFERENCE.match(reference or "")
    return match.group(1) if match else None


def _read_var(var: str) -> str | None:
    value = os.environ.get(var)
    return value if value and value.strip() else None


def _unset_var(connection: Connection) -> tuple[str, str] | None:
    """Return the first referenced variable that is unset, and what it holds."""
    for reference, what in (
        (connection.api_key, "API key"),
        (connection.api_base, "base URL"),
    ):
        var = _env_var(reference)
        if var and _read_var(var) is None:
            return var, what
    return None


def connection_credentials(connection: Connection) -> Credentials:
    """Return a connection's credentials as they are in the environment now.

    A base URL that names a variable must find it set: calling the provider's
    public host instead would bypass the endpoint the operator chose.

    Raises:
        ProviderKeyNotSetError: If a referenced variable is missing or blank.
    """
    unset = _unset_var(connection)
    if unset is not None:
        var, what = unset
        raise ProviderKeyNotSetError(
            f"No {what} is set for the {connection.provider.value} "
            f"provider ({var}), so its models cannot be called."
        )
    key_var = _env_var(connection.api_key)
    base_var = _env_var(connection.api_base)
    return Credentials(
        api_key=_read_var(key_var) if key_var else None,
        api_base=_read_var(base_var) if base_var else connection.api_base,
    )


@dataclass(frozen=True)
class Registry:
    """An immutable view of the merged registry."""

    entries: dict[str, ModelEntry]
    connections: dict[str, Connection]
    menu: tuple[str, ...]
    assignments: dict[ComponentId, str]
    # Read with the rest of this snapshot, so a model cached under it was
    # built from this registry and not from one swapped in meanwhile.
    generation: int = 0

    def entry(self, model_id: str) -> ModelEntry | None:
        """Return the catalog entry for an id, aliases folded, or `None`."""
        return self.entries.get(canonical_id(model_id))

    def menu_entries(self) -> list[ModelEntry]:
        """Return the entries users may pick, in menu order."""
        return [self.entries[entry_id] for entry_id in self.menu]

    def on_menu(self, model_id: str) -> bool:
        """Whether users may pick this id."""
        return canonical_id(model_id) in self.menu

    def assigned_id(self, component: ComponentId) -> str:
        """Return the id assigned to a component, as written in the config."""
        return self.assignments[component]

    def entry_for(self, component: ComponentId) -> ModelEntry:
        """Return the entry assigned to a component."""
        return self.entries[canonical_id(self.assigned_id(component))]

    def connection(self, connection_id: str) -> Connection:
        """Return a connection by id."""
        return self.connections[connection_id]

    def credentials(self, entry_id: str) -> Credentials:
        """Return the entry's credentials as they are in the environment now.

        Raises:
            KeyError: If the id is not in the catalog.
            ProviderKeyNotSetError: If the key variable is missing or blank.
        """
        entry = self.entries[canonical_id(entry_id)]
        return connection_credentials(self.connection(entry.connection))

    def availability(self, entry_id: str) -> Availability:
        """Return whether the variables the entry's connection names are set."""
        entry = self.entries[canonical_id(entry_id)]
        unset = _unset_var(self.connection(entry.connection))
        if unset is not None:
            return Availability(False, f"{unset[0]} is not set")
        return Availability(True)


def build_registry(layers: Sequence[RegistrySettings]) -> Registry:
    """Merge layers, lowest first, and check the result.

    Raises:
        RegistryConfigError: If a reference does not resolve.
    """
    connections: dict[str, Connection] = {}
    entries: dict[str, ModelEntry] = {}
    menu: list[str] = []
    for layer in layers:
        _check_unique_ids(layer)
        connections.update(layer.connections)
        entries.update({canonical_id(entry.id): entry for entry in layer.models})
        if layer.menu is not None or layer.models:
            menu = (
                list(layer.menu)
                if layer.menu is not None
                else [entry.id for entry in layer.models]
            )

    assignments = {
        component: _assignment(layers, component) for component in ComponentId
    }
    _check(entries, connections, menu, assignments)
    return Registry(
        entries=entries,
        connections=connections,
        menu=tuple(canonical_id(entry_id) for entry_id in menu),
        assignments=assignments,
    )


def _check_unique_ids(layer: RegistrySettings) -> None:
    seen: set[str] = set()
    for entry in layer.models:
        entry_id = canonical_id(entry.id)
        if entry_id in seen:
            raise RegistryConfigError(f"Model '{entry.id}' is listed more than once.")
        seen.add(entry_id)


def _assignment(layers: Sequence[RegistrySettings], component: ComponentId) -> str:
    """Return the model a component runs on, looking at the highest layer first.

    In each layer a component without its own assignment takes that layer's
    `copilot.agent`. So a layer that sets only the agent moves every component
    with it, and a single-provider setup needs one line instead of leaving the
    helpers on a connection it has no key for.
    """
    for layer in reversed(layers):
        assigned = layer.assignments.get(component) or layer.assignments.get(
            ComponentId.AGENT
        )
        if assigned:
            return assigned
    raise RegistryConfigError(f"No model is assigned to {component.value}.")


def _check(
    entries: dict[str, ModelEntry],
    connections: dict[str, Connection],
    menu: list[str],
    assignments: dict[ComponentId, str],
) -> None:
    for entry in entries.values():
        connection = connections.get(entry.connection)
        if connection is None:
            raise RegistryConfigError(
                f"Model '{entry.id}' uses unknown connection '{entry.connection}'."
            )
        if entry.deployment and connection.provider.value not in _DEPLOYMENT_PROVIDERS:
            raise RegistryConfigError(
                f"Model '{entry.id}' sets a deployment, which the "
                f"{connection.provider.value} provider does not use."
            )
    for entry_id in menu:
        if canonical_id(entry_id) not in entries:
            raise RegistryConfigError(f"Menu lists unknown model '{entry_id}'.")
    canonical_menu = [canonical_id(entry_id) for entry_id in menu]
    if len(set(canonical_menu)) != len(canonical_menu):
        raise RegistryConfigError("Menu lists a model more than once.")
    for component, assigned in assignments.items():
        if canonical_id(assigned) not in entries:
            raise RegistryConfigError(
                f"{component.value} is assigned unknown model '{assigned}'."
            )
    if not menu:
        raise RegistryConfigError("The menu lists no models.")
    agent = assignments[ComponentId.AGENT]
    if canonical_id(agent) not in canonical_menu:
        raise RegistryConfigError(
            f"{ComponentId.AGENT.value} is assigned '{agent}', which is not on the "
            "menu, so the picker would have no default."
        )


class _State:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.registry: Registry | None = None
        self.operator: RegistrySettings | None = None
        self.pushed: RegistrySettings | None = None
        self.fingerprint: str | None = None
        self.generation = 0


_state = _State()


def _read_operator_file() -> RegistrySettings | None:
    path = os.environ.get(MODELS_FILE_ENV_VAR)
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except (OSError, yaml.YAMLError) as exc:
        raise RegistryConfigError(
            f"Cannot read the model registry file {path} "
            f"({MODELS_FILE_ENV_VAR}): {type(exc).__name__}."
        ) from None
    return parse_settings(data, path)


def _layers(
    operator: RegistrySettings | None, pushed: RegistrySettings | None
) -> list[RegistrySettings]:
    return [load_defaults(), *(layer for layer in (operator, pushed) if layer)]


def load_registry() -> Registry:
    """Read the defaults and the operator file, merge with the pushed set and swap.

    Raises:
        RegistryConfigError: If a layer is invalid.
    """
    with _state.lock:
        operator = _read_operator_file()
        registry = build_registry(_layers(operator, _state.pushed))
        _state.generation += 1
        registry = replace(registry, generation=_state.generation)
        _state.operator = operator
        _state.registry = registry
        return registry


def current_registry() -> Registry:
    """Return the merged registry, loading it on first use."""
    registry = _state.registry
    return registry if registry is not None else load_registry()


def registry_generation() -> int:
    """Return how many times the registry was loaded or replaced."""
    return current_registry().generation


def apply_registry_settings(fingerprint: str, settings: RegistrySettings) -> bool:
    """Apply a pushed set on top of the defaults and the operator file.

    Returns:
        `False` if this fingerprint is already applied, else `True`.

    Raises:
        RegistryConfigError: If the merged result is invalid; the old set stays.
    """
    current_registry()
    with _state.lock:
        if fingerprint == _state.fingerprint:
            return False
        registry = build_registry(_layers(_state.operator, settings))
        _state.generation += 1
        _state.registry = replace(registry, generation=_state.generation)
        _state.pushed = settings
        _state.fingerprint = fingerprint
    structlogger.info(
        "copilot.model_registry.applied",
        fingerprint=fingerprint,
        models=len(settings.models),
    )
    return True


def reset_registry() -> None:
    """Forget all state. For tests."""
    with _state.lock:
        _state.registry = None
        _state.operator = None
        _state.pushed = None
        _state.fingerprint = None
    from rasa.builder.copilot.registry.factory import clear_model_cache

    clear_model_cache()


def check_registry_at_startup() -> None:
    """Load the registry, warn about unusable entries and build the usable ones.

    Raises:
        RegistryConfigError: If the configuration is invalid.
    """
    registry = load_registry()
    available = []
    for entry_id, entry in registry.entries.items():
        availability = registry.availability(entry_id)
        if availability.available:
            available.append(entry_id)
        else:
            structlogger.warning(
                "copilot.model_registry.entry_unavailable",
                model_id=entry.id,
                reason=availability.reason,
            )
    try:
        from rasa.builder.copilot.registry.factory import model_for
    except ImportError:
        # Without the Copilot extra there is nothing to build.
        return
    for entry_id in available:
        try:
            model_for(entry_id)
        except Exception as exc:
            structlogger.warning(
                "copilot.model_registry.entry_build_failed",
                model_id=entry_id,
                error_type=type(exc).__name__,
            )
