"""The organization's providers, as values the platform hands out.

A provider is a model provider's key that the organization sealed under a name, with
the address the key is spent at. A hosted run spends a provider. The SDK names one
with a :class:`Provider` from ``cmpnd.Client.get_provider``, never with a string, so a
mistyped name fails on the line that typed it rather than at a deploy::

    client = cmpnd.Client()
    luna = client.get_provider("luna-exec")
    client.deploy_program(program, provider=luna)

A provider holds its name, the protocols its endpoint serves and its ``api_base``. It
holds no key: nobody reads a sealed key back. Every member of the organization reads
its providers; a member sees the scheme and host of an ``api_base``, and an owner sees
the whole address.

This module imports nothing beyond the standard library at module scope, because the
hosted LM wrappers in :mod:`cmpnd.lm_configuration` check their ``provider`` against
:class:`Provider` wherever they run. The Client's ``get_provider`` and
``list_providers`` reach the platform on the Client's own account, through :func:`_get`
and :func:`_list`, so they run where ``cmpnd.Client.deploy_program`` and
``optimize_deployment`` run.

Deprecated names stay working and warn: the module functions :func:`get` and
:func:`list` (on the ``cmpnd.configure()`` account), the type names ``Credential`` and
``CredentialNotFound`` (the same classes as :class:`Provider` and
:class:`ProviderNotFound`), and the ``credential=`` keyword (:func:`chosen`).
"""

from __future__ import annotations

import builtins
import collections.abc
import difflib
import os
import warnings
from typing import TYPE_CHECKING, Any, NoReturn

# The route every member of an organization reads its providers from. The wire keeps
# the word "credentials".
_ROUTE = "/api/v1/org/credentials"

# A hosted kernel's environment holds this variable, and nothing reaches the platform
# from there.
_SANDBOX_ENV = "CMPND_SANDBOX"

# The deprecated type names, each the same class as its replacement.
_DEPRECATED_TYPES = {"Credential": "Provider", "CredentialNotFound": "ProviderNotFound"}


class ProviderNotFound(LookupError):
    """The organization holds no provider under the name asked for.

    ``name`` is the name asked for, ``names`` the names the organization holds, and
    ``nearest`` the closest of them, or None when none is close.
    ``cmpnd.CredentialNotFound`` is a deprecated name for this class.
    """

    def __init__(self, name: str, names: builtins.list[str], nearest: str | None):
        self.name = name
        self.names = names
        self.nearest = nearest
        super().__init__(_not_found_message(name, names, nearest))


class Provider:
    """One of the organization's named providers.

    ``cmpnd.Client.get_provider`` and ``list_providers`` read providers from the
    platform. ``for_testing`` builds an offline value for tests. Calling
    ``cmpnd.Provider(...)`` raises. A provider is frozen and holds no secret.
    ``cmpnd.Credential`` is a deprecated name for this class.

    ``name`` is what a deployment or run records. ``protocols`` are the wire protocols
    the provider's endpoint serves, such as ``chat_completions`` and ``system_one``; it
    is empty when the platform did not report them. ``api_base`` is where the key is
    spent: the scheme and host for a member, and the whole address for an owner. The
    platform checks the protocols again when a deploy or run names the provider, because
    an owner can change them in between, so these fields are for display.
    """

    __slots__ = ("name", "protocols", "api_base")

    name: str  # pyright: ignore[reportUninitializedInstanceVariable] -- set by _mint
    protocols: tuple[str, ...]  # pyright: ignore[reportUninitializedInstanceVariable] -- set by _mint
    api_base: str | None  # pyright: ignore[reportUninitializedInstanceVariable] -- set by _mint

    def __init__(self, *args: object, **kwargs: object) -> None:
        raise TypeError(
            "cmpnd.Provider comes from the platform. Look one up by its name on your cmpnd.Client: "
            "client.get_provider(NAME)"
        )

    @classmethod
    def for_testing(cls, name: str, *, protocols: tuple[str, ...] = (), api_base: str | None = None) -> Provider:
        """Build an offline provider for tests, without looking up an account.

        Serve still checks the named provider when a deployment or run uses it.
        Use ``client.get_provider(name)`` in application code to catch misspellings.
        """
        if not isinstance(name, str) or not name.strip():  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
            raise ValueError("a test provider needs a non-empty name")
        return _mint(name, tuple(protocols), api_base)

    def __setattr__(self, name: str, value: object) -> NoReturn:
        raise AttributeError(f"a cmpnd.Provider is frozen, so {name!r} cannot be set")

    def __delattr__(self, name: str) -> NoReturn:
        raise AttributeError(f"a cmpnd.Provider is frozen, so {name!r} cannot be deleted")

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Provider):
            return NotImplemented
        return (self.name, self.protocols, self.api_base) == (other.name, other.protocols, other.api_base)

    def __hash__(self) -> int:
        return hash((self.name, self.protocols, self.api_base))

    def __repr__(self) -> str:
        protocols = builtins.list(self.protocols)
        return f"cmpnd.Provider(name={self.name!r}, protocols={protocols!r}, api_base={self.api_base!r})"


if TYPE_CHECKING:
    from cmpnd_ingest.endpoints import Endpoints

    # Type checkers read the deprecated names as the classes; at run time __getattr__
    # returns them with a warning.
    Credential = Provider
    CredentialNotFound = ProviderNotFound


def __getattr__(name: str) -> Any:
    """Return a deprecated type name's class, with a warning that names its replacement."""
    if name in _DEPRECATED_TYPES:
        return _deprecated_type(__name__, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _deprecated_type(owner: str, name: str) -> Any:
    """``owner``'s deprecated ``name``, which warns once per access. ``owner`` is how the caller spelled the module."""
    new = _DEPRECATED_TYPES[name]
    warnings.warn(
        f"{owner}.{name} is deprecated; use cmpnd.{new}, the same class.",
        DeprecationWarning,
        stacklevel=3,
    )
    return globals()[new]


def _mint(name: str, protocols: tuple[str, ...], api_base: str | None) -> Provider:
    """Build a frozen provider from listing metadata or an offline test."""
    value = object.__new__(Provider)
    object.__setattr__(value, "name", name)
    object.__setattr__(value, "protocols", protocols)
    object.__setattr__(value, "api_base", api_base)
    return value


def get(name: str, *, api_key: str | None = None, endpoint: str | None = None) -> Provider:
    """Deprecated: use ``client.get_provider(name)`` on a ``cmpnd.Client``.

    It reads the ``cmpnd.configure()`` account, or ``api_key`` / ``endpoint`` when
    given, and never a Client's.
    """
    shown = repr(name) if isinstance(name, str) and name.strip() else "NAME"  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
    _warn("get", f"get_provider({shown})")
    _refuse_in_sandbox()
    return _get(name, lambda: _client(api_key, endpoint), "cmpnd.credentials.get")


def list(*, api_key: str | None = None, endpoint: str | None = None) -> builtins.list[Provider]:
    """Deprecated: use ``client.list_providers()`` on a ``cmpnd.Client``.

    It reads the ``cmpnd.configure()`` account, or ``api_key`` / ``endpoint`` when
    given, and never a Client's.
    """
    _warn("list", "list_providers()")
    _refuse_in_sandbox()
    return _list(_client(api_key, endpoint))


def _warn(old: str, new: str) -> None:
    warnings.warn(
        f"cmpnd.credentials.{old}() is deprecated; use client.{new} on your cmpnd.Client, which reads that "
        f"client's account. cmpnd.credentials.{old} reads the cmpnd.configure() account.",
        DeprecationWarning,
        stacklevel=3,
    )


def _get(name: str, connect: collections.abc.Callable[[], Any], where: str) -> Provider:
    """The organization's provider named ``name``, read through ``connect()``.

    ``connect`` returns the HTTP client, so a bad name is refused before anything
    resolves an account. Raises :class:`ProviderNotFound` when the organization holds
    none under that name. The error lists the names it does hold and the nearest one.
    ``where`` is the caller's spelling, for the refusal of a name that is not a string.
    """
    if not isinstance(name, str) or not name.strip():  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
        raise TypeError(f"{where} takes a provider's name, such as 'openai' (got {name!r})")
    held = _list(connect())
    for provider in held:
        if provider.name == name:
            return provider
    names = sorted(provider.name for provider in held)
    close = difflib.get_close_matches(name, names, n=1, cutoff=0.5)
    raise ProviderNotFound(name, names, close[0] if close else None)


def _list(transport: Any) -> builtins.list[Provider]:
    """Every provider the organization holds, in the platform's order."""
    answer = transport.get(_ROUTE) or {}
    items = answer.get("credentials") if isinstance(answer, dict) else None
    return [_from_listing(item) for item in items or [] if isinstance(item, dict) and item.get("kind", "lm") == "lm"]


def _refuse_in_sandbox() -> None:
    """Refuse a lookup inside a hosted kernel, which cannot reach the platform."""
    if os.environ.get(_SANDBOX_ENV) == "1":
        raise RuntimeError(
            "a provider lookup reads the organization's providers from the platform, which a hosted "
            "program cannot reach. Name a provider in the call that deploys or optimizes the program, "
            "on your machine: client.deploy_program(program, provider=client.get_provider(NAME))."
        )


def chosen(provider: object, credential: object, where: str) -> Any:
    """The provider a call names, from ``provider=`` or the deprecated ``credential=``.

    ``where`` is the call's own spelling, such as ``cmpnd.Client.deploy_program``.
    ``credential=`` warns and names ``provider=``. Both at once is refused, because
    two answers to one question would hide which one the call spends.
    """
    if credential is None:
        return provider
    if provider is not None:
        raise TypeError(f"{where} takes provider= or the deprecated credential=, not both. Pass only provider=.")
    warnings.warn(
        f"{where}(credential=) is deprecated; pass provider= instead, as in provider=client.get_provider(NAME).",
        DeprecationWarning,
        stacklevel=3,
    )
    return credential


def name_of(provider: object, where: str) -> str | None:
    """The name a ``provider=`` argument records, or None when it names none.

    ``where`` is the caller's own spelling of the parameter, such as
    ``cmpnd.Client.deploy_program(provider=)``. A string is refused, and the refusal
    shows the ``client.get_provider`` line to write instead, because a name typed at
    each use is where a typo hides until the platform refuses the deploy.
    """
    if provider is None:
        return None
    if isinstance(provider, Provider):
        return provider.name
    if isinstance(provider, str):
        raise TypeError(
            f"{where} takes a cmpnd.Provider, not the string {provider!r}. Look the provider up "
            f"where you name it, so a mistyped name fails on that line: "
            f"provider=client.get_provider({provider!r})"
        )
    raise TypeError(f"{where} takes a cmpnd.Provider from client.get_provider(NAME) (got {type(provider).__name__})")


def _from_listing(item: dict[str, Any]) -> Provider:
    name = item.get("name") or item.get("target")
    if not isinstance(name, str) or not name:
        raise ValueError(f"the platform listed a provider with no name: {sorted(item)}")
    protocols = item.get("protocols") or []
    api_base = item.get("api_base")
    return _mint(
        name,
        tuple(str(protocol) for protocol in protocols),
        api_base if isinstance(api_base, str) and api_base else None,
    )


def _not_found_message(name: str, names: builtins.list[str], nearest: str | None) -> str:
    if not names:
        return (
            f"the organization holds no provider named {name!r}, and holds none at all. "
            f"An owner adds one with `cmpnd providers add {name} --type PROVIDER`."
        )
    message = f"the organization holds no provider named {name!r}."
    if nearest is not None:
        message += f" Did you mean {nearest!r}?"
    message += f" It holds: {', '.join(names)}."
    return message


def _client(api_key: str | None, endpoint: str | Endpoints | None) -> Any:
    """Build a transport on the ``cmpnd.configure()`` account, as ``cmpnd._traces`` does.

    Only the deprecated :func:`get` and :func:`list` use it. The transport is imported
    here rather than at module scope, so a hosted kernel can import this module for
    :class:`Provider` without the HTTP stack it does not carry.
    """
    from . import _account, _http, configuration

    cfg = configuration.get_config()
    addresses = _account.endpoints(endpoint, cfg.endpoints if cfg else None)
    resolved_key = _account.api_key(api_key, addresses.app, cfg.api_key if cfg else None)
    if not resolved_key:
        raise _http.ApiError(_account.missing_key_message(addresses.app))
    return _http.ApiClient(resolved_key, addresses)
