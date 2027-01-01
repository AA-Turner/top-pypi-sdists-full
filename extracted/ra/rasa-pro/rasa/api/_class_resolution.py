"""Shared class resolution for Mantle ``rasa.api.<stage>._factory`` modules.

Every stage factory turns an ``integrations.yml`` type into a class: a builtin
short name, or a ``module.path.ClassName`` import path that is then checked
against the published contract. The lookup, the import, and the contract
checks several stages repeat live here so they cannot drift. Which methods a
stage requires and how an instance is constructed stay in the stage factory.

This module resolves classes only. The Mantle agent-load entrypoint that calls
the stage factories is ``rasa.mantle.config.integration_factory``.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from rasa.api.versioning import (
    AmbiguousApiVersionError,
    ResolvedApiVersion,
    UnknownApiVersionError,
    current_version,
    resolve_version,
)
from rasa.shared.exceptions import RasaException


@dataclass(frozen=True)
class ResolveErrors:
    """Exception types raised for each way an import path can fail to resolve.

    Stages raise ``RasaException`` throughout. Knowledge stores keep the
    built-in exception types their published factory has always raised.
    """

    invalid_type: type[Exception] = RasaException
    import_failed: type[Exception] = RasaException
    not_a_class: type[Exception] = RasaException


_RASA_ERRORS = ResolveErrors()


def import_version_module(
    component: str,
    name: str,
    *,
    version: str | None = None,
) -> Any:
    """Import ``rasa.api.<component>.<version>.<name>``.

    ``version`` defaults to the current published version of ``component``.
    """
    resolved = version or current_version(component)
    return importlib.import_module(f"rasa.api.{component}.{resolved}.{name}")


def import_version_base(component: str, *, version: str | None = None) -> Any:
    """Import the published ``base`` module for ``component``."""
    return import_version_module(component, "base", version=version)


def resolve_integration_class(
    config_type: str,
    *,
    kind: str,
    load_builtins: Callable[[], Mapping[str, type]],
    validate: Callable[[type, str], None],
    errors: ResolveErrors = _RASA_ERRORS,
) -> type:
    """Resolve a builtin short name or a ``module.path.ClassName`` import path.

    A name without a dot is looked up among the builtins. Anything else is
    imported and handed to ``validate``. Builtins are returned unvalidated;
    a factory that also validates builtins does so itself.

    Args:
        config_type: Builtin short name or dotted import path.
        kind: Human-readable kind used in error messages (for example
            ``lock store``).
        load_builtins: Returns the short name → class map for the current
            version. Called only for a name without a dot, so an import path
            never imports the builtin backends.
        validate: Checks an imported class against the stage contract and
            raises when it does not satisfy it. Receives the class and
            ``config_type``.
        errors: Exception types for the three import failures.

    Raises:
        Exception: The matching type from ``errors`` when ``config_type`` is
            neither a builtin nor an import path, when its module cannot be
            imported, or when the name is not a class. Whatever ``validate``
            raises propagates unchanged.
    """
    if "." not in config_type:
        builtin = load_builtins().get(config_type.lower())
        if builtin is not None:
            return builtin

    try:
        module_name, class_name = config_type.rsplit(".", 1)
        module = importlib.import_module(module_name)
    except ValueError as error:
        raise errors.invalid_type(
            f"Invalid {kind} type '{config_type}'. "
            f"Expected a builtin name ({', '.join(sorted(load_builtins()))}) "
            f"or module.path.ClassName."
        ) from error
    except ModuleNotFoundError as error:
        raise errors.import_failed(
            f"Cannot retrieve class from path {config_type}."
        ) from error

    external_class = getattr(module, class_name, None)
    if not isinstance(external_class, type):
        raise errors.not_a_class(f"{config_type} did not resolve to a class.")

    validate(external_class, config_type)
    return external_class


def require_published_version(
    cls: type,
    component: str,
    *,
    message: str,
    error_type: type[Exception] = RasaException,
) -> ResolvedApiVersion:
    """Resolve the published version of ``cls`` or raise ``error_type``.

    Use this where a stage reports an unversioned or ambiguous class in its
    own words. A stage that lets the versioning errors through calls
    ``resolve_version`` directly.
    """
    try:
        return resolve_version(cls, component)
    except (UnknownApiVersionError, AmbiguousApiVersionError) as error:
        raise error_type(message) from error


def require_version_base(
    cls: type,
    resolved: ResolvedApiVersion,
    base_attr: str,
    *,
    config_type: str,
) -> type:
    """Require ``cls`` to subclass ``base_attr`` of its own published version.

    A class can resolve to a version through any published type, such as a
    storage port. This checks it against the base customers are meant to
    subclass, and returns that base.
    """
    version_base: type = getattr(
        import_version_base(resolved.component, version=resolved.version),
        base_attr,
    )
    if not issubclass(cls, version_base):
        raise RasaException(
            f"{config_type} must be a subclass of "
            f"rasa.api.{resolved.component}.{resolved.version}.{base_attr}."
        )
    return version_base


def reject_compatibility_bases(
    cls: type,
    resolved: ResolvedApiVersion,
    *,
    config_type: str,
    contract: str,
) -> None:
    """Reject a class that reaches the published contract through ``rasa.core``.

    The ``rasa.core`` classes that subclass a published base are compatibility
    shims for the other engine. A Mantle customization subclasses the published
    contract directly.
    """
    matched_base_index = cls.__mro__.index(resolved.matched_base)
    if any(
        base.__module__.startswith("rasa.core.")
        for base in cls.__mro__[:matched_base_index]
    ):
        raise RasaException(
            f"{config_type} must subclass the published "
            f"rasa.api.{resolved.component}.{resolved.version} {contract} "
            "contract, not an internal compatibility class."
        )


def require_implemented(
    cls: type,
    base: type,
    method_names: Iterable[str],
    *,
    config_type: str,
) -> None:
    """Require ``cls`` to override each named method of ``base``.

    Raised before construction, so a class that inherits an abstract method is
    reported without running customer code.
    """
    for method_name in method_names:
        if getattr(cls, method_name, None) is getattr(base, method_name):
            raise RasaException(f"{config_type} must implement {method_name}().")
