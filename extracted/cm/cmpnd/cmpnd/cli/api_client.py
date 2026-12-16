"""CLI credential resolution over the shared HTTP transport.

The transport itself (``ApiClient``) and its error (``ApiError``) live in
``cmpnd._http`` so the CLI and the programmatic library client share one wire.
This module adds the CLI-only pieces on top: reading the endpoint and API key
from ``--api-key`` / ``--endpoint`` flags, the environment, and the stored login
credentials. ``CliError`` is the historical CLI name for the shared error and
stays as an alias so existing handlers keep raising and catching it.
"""

from __future__ import annotations

import os
from typing import Any

from cmpnd_ingest.endpoints import Endpoints

from .. import _account, _http
from . import credentials

# The shared transport and its error, re-exported under the names the CLI has
# always used. `CliError` is `ApiError` — the CLI names it for the process exit
# it carries; both are the same class.
ApiClient = _http.ApiClient
ApiError = _http.ApiError
CliError = _http.ApiError


def resolve_endpoint(args: Any) -> str:
    """The platform's address: ``--endpoint``, else ``CMPND_ENDPOINT``, else the public platform."""
    return resolve_endpoints(args).app


def resolve_endpoints(args: Any) -> Endpoints:
    """The platform ``--endpoint``, else ``CMPND_ENDPOINT``, else the default names."""
    return _account.endpoints(getattr(args, "endpoint", None))


def credential_override(args: Any) -> str | None:
    """Name the source of a key that takes precedence over the stored ones, if any.

    ``--api-key`` and ``CMPND_API_KEY`` both win over the credential store (see
    ``resolve_config``), so while either is set, the store's active pointer
    does not decide which key commands use.
    """
    if getattr(args, "api_key", None):
        return "--api-key"
    if os.getenv("CMPND_API_KEY"):
        return "CMPND_API_KEY"
    return None


def scope_key(api_key: str, endpoint: str) -> str:
    entry_id = credentials.support_entry(endpoint)
    return f"cs_{entry_id}.{api_key}" if entry_id else api_key


def require_home_org(endpoint: str) -> None:
    if credentials.support_entry(endpoint):
        raise CliError("Leave the support session first with `cmpnd admin org leave`.")


def resolve_config(args: Any, *, use_support: bool = True) -> tuple[str, str]:
    """Resolve API key and endpoint.

    Order: ``--api-key`` flag → ``CMPND_API_KEY`` env → stored credentials
    (keyed by endpoint). An active support session scopes the chosen key.
    The stored-credentials fallback is what makes
    ``cmpnd login`` stick across shell sessions.
    """
    endpoint = resolve_endpoint(args)
    api_key = getattr(args, "api_key", None) or os.getenv("CMPND_API_KEY") or credentials.load(endpoint)
    if not api_key:
        raise CliError("Not logged in. Run `cmpnd login`, pass --api-key, or set CMPND_API_KEY.")
    return (scope_key(api_key, endpoint) if use_support else api_key), endpoint
