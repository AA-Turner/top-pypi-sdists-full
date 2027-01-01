"""A saved key and the server it is for, as one pair (`../DESIGN.md`, "A key goes home").

The rule itself is `foundation/machine_slot` (`can_send_key`), which the hooks, the tap, pi and the launcher copy."""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import TYPE_CHECKING, NamedTuple

from probe.foundation.machine_slot import TOKEN_KEY, can_send_key, is_our_address

if TYPE_CHECKING:
    from ..settings import Settings

#: The fields of `Settings` a request can carry as its key.
_SETTINGS_KEYS = ("token", "mcp_token", "service_token", "ingest_token")


class KeyPair(NamedTuple):
    """A server and the key that may go to it; `refusal` says why a saved key was left out."""

    server: str
    key: str | None
    refusal: str | None = None


def get_saved_server(context: Mapping | None) -> str:
    """The server a saved sign-in is for: the one it names, else ours."""
    from ..settings import BASE_URL_KEY, DEFAULT_BASE_URL

    return str((context or {}).get(BASE_URL_KEY) or DEFAULT_BASE_URL).rstrip("/")


def get_saved_pair(context: Mapping | None, field: str = TOKEN_KEY) -> KeyPair:
    """A saved sign-in's server and the key in `field` that may go there: None without one, or with a self-hosted
    server's key and no address of its own."""
    context = context or {}
    server, key = get_saved_server(context), context.get(field)
    if not isinstance(key, str) or not key.strip():
        return KeyPair(server, None)
    refusal = get_key_refusal(key, server, context)
    return KeyPair(server, None if refusal else key, refusal)


def get_key_refusal(key: str | None, server: str, context: Mapping | None = None) -> str | None:
    """Why `key` may not go to `server`, in words for a person; None when it may."""
    from ..hosted import remove_url_login

    if can_send_key(key, server, context):
        return None
    if not is_our_address(server):
        place = remove_url_login(server) or "<that server>"
        return (f"the saved key is for {remove_url_login(get_saved_server(context)) or 'another server'}, so it was not "
                f"sent to {place}, your team's own Probe server. Sign in there: `probe login --base-url {place}`")
    home = (context or {}).get("base_url")
    is_known = isinstance(home, str) and bool(home.strip()) and not is_our_address(home)
    own = (remove_url_login(home) if is_known else None) or "<your server's address>"
    return (f"this key is from your team's own Probe server, so it was not sent to {remove_url_login(server) or server}. "
            f"Set PROBE_BASE_URL={own}, or sign in there: `probe login --base-url {own}`")


def refuse_foreign_key(key: str | None, server: str) -> None:
    """The last check before a request leaves: AuthError for a self-hosted key on its way to us."""
    from ... import errors

    refusal = get_key_refusal(key, server)
    if refusal:
        raise errors.AuthError(refusal)


def drop_refused_keys(settings: "Settings", context: Mapping | None) -> "Settings":
    """`settings` without the keys that may not go to its server, and why (`foreign_key`), raised by the first request
    that needs one. Never raised here: a sign-in to another server resolves settings too."""
    for field in _SETTINGS_KEYS:
        refusal = get_key_refusal(getattr(settings, field), settings.base_url, context)
        if refusal:
            setattr(settings, field, None)
            settings.foreign_key = refusal
    return settings


def keep_stored_keys_home(
    settings: "Settings", stored: Mapping, context_name: str | None = None, env: Mapping[str, str] | None = None,
) -> "Settings":
    """Plan D26: a stored key is only ever sent to the address it was stored for. Where `settings`
    aim elsewhere (an address from the environment, a registry entry, a pinned op), only the
    environment's own keys go there: the stored login's that `resolve` may have paired with it are
    dropped. AuthError when no key is left. The one rule for the drain and the box watcher.
    `env`: the environment `settings` were resolved from, when not this process's (`resolve`)."""
    from ... import errors
    from ...session_marker import SIGN_IN_HINT
    from ..hosted import is_same_service
    from ..settings import normalize_endpoint

    env = os.environ if env is None else env
    stored_base = normalize_endpoint(get_saved_server(stored))
    if is_same_service(stored_base, settings.base_url):
        return settings
    if settings.token and settings.token == stored.get("token") and not env.get("PROBE_TOKEN"):
        settings.token = None
    if (settings.ingest_token and settings.ingest_token == stored.get("ingest_token")
            and not env.get("PROBE_INGEST_TOKEN")):
        settings.ingest_token = None
    if not (settings.token or settings.ingest_token):
        raise errors.AuthError(
            f"the login stored for context {context_name or '<default>'} is {stored_base}'s, never sent to "
            f"{settings.base_url}; to sign in, {SIGN_IN_HINT}; or set PROBE_TOKEN for that address"
        )
    return settings
