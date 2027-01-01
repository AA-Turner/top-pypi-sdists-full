"""Resolve a custom class from its ``rasa.api.<component>.vN`` ancestry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import structlog

from rasa.api.versioning.discover import (
    api_versions_in_mro,
    current_version,
    ensure_previous_adapter,
    load_adapt_previous,
    parse_api_module,
    previous_version,
)
from rasa.api.versioning.exceptions import (
    AmbiguousApiVersionError,
    MissingApiAdapterError,
    UnknownApiVersionError,
)

structlogger = structlog.get_logger()


@dataclass(frozen=True)
class ResolvedApiVersion:
    """Result of matching a custom class against published API packages."""

    # Which stage package was matched, e.g. "knowledge" or "voice.asr".
    component: str

    # Version label from that package path, e.g. "v1".
    version: str

    # The rasa.api base/builtin class found in the MRO for that version.
    matched_base: type

    # True if ``version`` is the highest installed version for ``component``.
    is_current: bool


def resolve_version(cls: type, component: str) -> ResolvedApiVersion:
    """Match ``cls`` to exactly one ``rasa.api.<component>.vN`` version.

    Discovery is path-based: any base whose ``__module__`` lives under
    ``rasa.api.<component>.vN`` counts. Multiple classes from the same version
    package (base + builtins) are one match.

    Raises:
        UnknownApiVersionError: No published version in the MRO.
        AmbiguousApiVersionError: Bases from more than one version in the MRO.
    """
    found = api_versions_in_mro(cls, component)
    if not found:
        raise UnknownApiVersionError(
            f"Class '{cls.__module__}.{cls.__qualname__}' does not extend a "
            f"published rasa.api base for component '{component}'. "
            f"Subclass a class imported from rasa.api.{component}.vN."
        )
    if len(found) > 1:
        detail = ", ".join(
            f"{version} ({base.__module__}.{base.__qualname__})"
            for version, base in sorted(found.items())
        )
        raise AmbiguousApiVersionError(
            f"Class '{cls.__module__}.{cls.__qualname__}' matches more than one "
            f"rasa.api.{component} version: {detail}. "
            f"Subclass exactly one versioned package."
        )

    version, matched_base = next(iter(found.items()))
    current = current_version(component)
    return ResolvedApiVersion(
        component=component,
        version=version,
        matched_base=matched_base,
        is_current=version == current,
    )


def prepare_instance(instance: Any, component: str) -> Any:
    """Resolve ``instance`` and wrap previous versions for the runtime.

    Call sites should only see the current interface. Previous-version
    instances are passed through ``adapt_previous`` exported by the current
    version package. When a previous version is published, the adapter must
    exist even if this instance is already current.
    """
    ensure_previous_adapter(component)

    resolved = resolve_version(type(instance), component)
    class_path = f"{type(instance).__module__}.{type(instance).__qualname__}"

    if resolved.is_current:
        structlogger.info(
            "rasa.api.prepare_instance",
            component=component,
            class_path=class_path,
            version=resolved.version,
            adapter_applied=False,
        )
        return instance

    current = current_version(component)
    supported_previous = previous_version(component)
    if supported_previous is None or resolved.version != supported_previous:
        supported = f"the current version ({current}) is supported"
        if supported_previous is not None:
            supported = (
                f"only the current version ({current}) and previous "
                f"({supported_previous}) are supported"
            )
        raise UnknownApiVersionError(
            f"Class '{class_path}' uses rasa.api.{component}.{resolved.version}, "
            f"but {supported}."
        )

    adapt = load_adapt_previous(component, current)
    wrapped = adapt(instance)
    try:
        wrapper_is_current = resolve_version(type(wrapped), component).is_current
    except (UnknownApiVersionError, AmbiguousApiVersionError) as error:
        raise MissingApiAdapterError(
            f"adapt_previous for rasa.api.{component}.{current} must return an "
            f"object that implements the current interface; got "
            f"{type(wrapped).__module__}.{type(wrapped).__qualname__}."
        ) from error
    if not wrapper_is_current:
        raise MissingApiAdapterError(
            f"adapt_previous for rasa.api.{component}.{current} must return an "
            f"object that implements the current interface; got "
            f"{type(wrapped).__module__}.{type(wrapped).__qualname__}."
        )

    structlogger.info(
        "rasa.api.prepare_instance",
        component=component,
        class_path=class_path,
        version=resolved.version,
        adapter_applied=True,
    )
    return wrapped


def describe_api_class(cls: type) -> str | None:
    """Return ``component.vN`` for a class living under ``rasa.api``, else None."""
    ref = parse_api_module(getattr(cls, "__module__", None))
    if ref is None:
        return None
    return f"{ref.component}.{ref.version}"
