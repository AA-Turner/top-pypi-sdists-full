"""Errors for ``rasa.api`` version resolution."""

from __future__ import annotations

from rasa.shared.exceptions import RasaException


class ApiVersionError(RasaException):
    """Base error for versioned public API loading."""


class ApiRegistryError(ApiVersionError):
    """Invalid or missing ``rasa.api`` package layout."""


class MissingApiAdapterError(ApiVersionError):
    """Previous version exists but the current package has no ``adapt_previous``."""


class UnknownApiVersionError(ApiVersionError):
    """Custom class matches no published ``rasa.api`` version for the component."""


class AmbiguousApiVersionError(ApiVersionError):
    """Custom class matches more than one published version for the component."""
