"""Bind-address safety (2026-07-15).

AgntSpace has **no authentication of any kind**. The middleware stack is
CORS → Error → Contract → Activity; there is no token, no session, no API key,
and CORS is a browser-side control that does nothing to a non-browser client and
does not apply to WebSockets at all. Every one of the four WebSocket routes
accepts without an origin check.

That is a deliberate, documented position — ``docs/threat-model.md`` §9.8 accepts
it, reasoning that "any process with local code execution as the same user has
already defeated the threat model". **The acceptance is conditioned entirely on
the server being reachable only from the local machine**, and §9.8 names its own
revisit trigger: "If AgntSpace adds a ``--host 0.0.0.0`` mode or a remote-access
story."

Until now the only thing enforcing that condition was a default value: ``--host``
is free text on seven CLI commands, wildcard binds are explicitly *supported*
elsewhere in the CLI, and nothing rejected one. A single ``--host 0.0.0.0`` handed
the whole API — vault read/write, cron scripts, finance records — to anyone on the
LAN, silently, with the threat model still claiming it was fine.

This module is that condition, made executable. It is worth its keep with or
without the terminal; the terminal (which adds a shell to the surface above) is
what made it urgent rather than what made it necessary.

Escape hatch: the bind is refused unless the operator *explicitly* opts in via
``[server] allow_remote_bind = true``. Opting in is legitimate (a homelab box, a
trusted VLAN) — it just must be a decision someone made, not a flag they typed
without knowing it removed the only thing standing between their vault and the
network.
"""

from __future__ import annotations

import ipaddress
import socket

__all__ = [
    "RemoteBindRefused",
    "is_loopback_host",
    "check_bind_host",
    "remote_bind_allowed",
]


class RemoteBindRefused(RuntimeError):
    """Raised when a non-loopback bind is requested without an explicit opt-in."""


def is_loopback_host(host: str) -> bool:
    """True when binding ``host`` exposes the server to this machine only.

    Resolves rather than string-matches. ``127.0.0.1`` is not the only loopback
    address: the whole ``127.0.0.0/8`` block is, as is ``::1``, and ``localhost``
    is a name that must be looked up rather than assumed. Conversely ``0.0.0.0``
    and ``::`` are *unspecified* rather than loopback — they mean "every
    interface", which is the case this exists to catch.

    Unknown / unresolvable hosts return False: a bind address we cannot reason
    about is not one we may quietly call safe (fail closed).
    """
    h = (host or "").strip().lower()
    if not h:
        # uvicorn's own default is 127.0.0.1; an empty string never reaches it
        # as a wildcard. Treat as local.
        return True
    # Strip an IPv6 literal's brackets ("[::1]" is a valid way to write it).
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        pass  # not a literal address — fall through to name resolution
    try:
        infos = socket.getaddrinfo(h, None)
    except (socket.gaierror, UnicodeError):
        return False
    if not infos:
        return False
    # Every address the name resolves to must be loopback. A name that resolves
    # to both 127.0.0.1 and a LAN address still exposes the LAN address.
    for info in infos:
        addr = info[4][0]
        try:
            if not ipaddress.ip_address(addr).is_loopback:
                return False
        except ValueError:
            return False
    return True


def remote_bind_allowed() -> bool:
    """Read the ``[server] allow_remote_bind`` opt-in from config.toml.

    Lives here rather than at each call site because it is half of the rule:
    ``check_bind_host`` decides what to do, this decides whether the operator
    opted in, and a second copy of the read is a second place for the two to
    drift. The CLI guard had the only copy, which is why the ``POST
    /autostart`` route — a second path that installs a daemon with a
    ``--host`` — had no check at all.

    **Fails closed.** An unreadable or malformed config must not silently
    grant an exposure it cannot be shown to have authorized.
    """
    import tomllib

    from agntspace.infra.config import app_home

    try:
        config_path = app_home() / "config.toml"
        if not config_path.exists():
            return False
        with open(config_path, "rb") as f:
            cfg = tomllib.load(f)
        return bool(cfg.get("server", {}).get("allow_remote_bind", False))
    except Exception:
        return False


def check_bind_host(host: str, *, allow_remote: bool) -> None:
    """Refuse a non-loopback bind unless the operator explicitly opted in.

    Raises :class:`RemoteBindRefused` with an actionable message. Callers that
    want to *ask* rather than enforce should use :func:`is_loopback_host`.
    """
    if is_loopback_host(host) or allow_remote:
        return
    # ASCII only, deliberately: this message is printed to a Windows console
    # that is cp1252 by default, where a bullet or a section sign renders as a
    # replacement char (see memory feedback_cli_output_cp1252_safe). A security
    # warning that arrives as mojibake teaches nothing.
    raise RemoteBindRefused(
        f"Refusing to bind {host!r}: a non-loopback bind puts your vault, your "
        f"integrations and the job scheduler one credential away from every "
        f"machine that can reach this port. That is a decision to make on "
        f"purpose.\n\n"
        f"  - To serve only this machine (recommended): drop --host, or pass "
        f"--host 127.0.0.1\n"
        f"  - To be the node other devices connect to: Settings > Security > "
        f"Node > 'Listen on the network', or 'agntspace node listen', or set "
        f"'allow_remote_bind = true' under the [server] table in "
        f"~/.agntspace/config.toml. Every other device then pairs or presents "
        f"a token; serve TLS so credentials do not travel in the clear.\n\n"
        f"See docs/threat-model.md sections 9.8 and 9.35."
    )
