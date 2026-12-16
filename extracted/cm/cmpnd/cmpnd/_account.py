"""Find the account a call acts as: its endpoint and API key.

Every SDK entry point finds the account the way the CLI does, so a user who ran
``cmpnd login`` once needs no ``CMPND_API_KEY`` in any script. The key comes from
the first of these that names one:

1. the ``api_key=`` argument
2. what ``cmpnd.configure()`` set, for the readers that consult it
3. ``CMPND_API_KEY``
4. the key ``cmpnd login`` stored for the endpoint, which is the active org's

The stored key belongs to one endpoint, so the endpoint is found first.

The endpoint is the platform's address, the one ``CMPND_ENDPOINT`` names and
``cmpnd login`` stores keys under. :func:`endpoints` finds it, and the platform
states its API and ingest addresses (:class:`cmpnd_ingest.endpoints.Endpoints`).

This module imports only the standard library at module scope, because
:mod:`cmpnd.credentials` must import in a hosted kernel. The credential store is
imported when a call reaches it.
"""

from __future__ import annotations

import os

from cmpnd_ingest.endpoints import HOSTED_APP, Endpoints

DEFAULT_ENDPOINT = HOSTED_APP

# A hosted kernel sets this in its own environment (cmpnd.credentials reads it too).
SANDBOX_ENV = "CMPND_SANDBOX"


def endpoints(explicit: str | Endpoints | None, configured: Endpoints | None = None) -> Endpoints:
    """The argument's platform, else the configured one, else ``CMPND_ENDPOINT``'s, else the public platform."""
    if isinstance(explicit, Endpoints):
        return explicit
    if explicit:
        return Endpoints(explicit)
    if configured is not None:
        return configured
    return Endpoints(os.getenv("CMPND_ENDPOINT") or DEFAULT_ENDPOINT)


def api_key(explicit: str | None, for_endpoint: str, configured: str | None = None) -> str | None:
    """The first key the resolution order above finds for ``for_endpoint``, or None."""
    return explicit or configured or os.getenv("CMPND_API_KEY") or stored_key(for_endpoint)


def stored_key(for_endpoint: str) -> str | None:
    """The key ``cmpnd login`` stored for ``for_endpoint``: the active org's, else the one not yet bound to an org.

    None in a hosted kernel, without a look at the store. The kernel has no login and
    no home directory, and its sandbox traps a file access, so nothing there may try.
    """
    if os.environ.get(SANDBOX_ENV) == "1":
        return None
    from .cli import credentials

    return credentials.load(for_endpoint)


def missing_key_message(for_endpoint: str) -> str:
    """What to tell a caller no source gave a key."""
    return (
        f"API key required for {for_endpoint}. Pass api_key=, set CMPND_API_KEY, "
        "or run `cmpnd login` to store a key for this endpoint."
    )
