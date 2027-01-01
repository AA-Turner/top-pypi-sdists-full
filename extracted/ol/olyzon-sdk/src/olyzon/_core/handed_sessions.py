"""A grant's sessions, handed by the service that holds the grant to a process
it does not trust with its own credential: a script in a sandbox. The TypeScript
SDK's `core/handed-sessions.ts`, with the same string: what one SDK hands, the
other reads. The service exchanges the grant on a key made for that process
(`hand_sessions`); the process signs its calls with them (`HandedUserClient`),
and gets no other: it holds nothing the STS would exchange. They end within 5
minutes, and never after their grant.
"""

from __future__ import annotations

import base64
import json
import os
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .dpop import DpopKey, b64url
from .errors import ConfigurationError, StsError
from .session import GrantReference, Session, SessionRequest, UserClient, session_claims


@dataclass(frozen=True)
class HandedSessions:
    """What is handed, as JSON: a secret, for as long as its sessions last."""

    #: The seed of the DPoP key the sessions are bound to (base64url in the JSON).
    seed: bytes = field(repr=False)
    grant: GrantReference
    #: A session of the grant's subject per service, by registry name.
    sessions: Mapping[str, str] = field(repr=False)


def _handed(seed: bytes, grant: GrantReference, sessions: Mapping[str, str]) -> str:
    return json.dumps(
        {
            "key": b64url(seed),
            "grant": {"id": grant.id, "org": grant.org},
            "sessions": sessions,
        },
        separators=(",", ":"),
    )


def hand_sessions(user: UserClient, grant: GrantReference, services: Sequence[str]) -> str:
    """Exchanges `grant` for a session per service, on a new key, as one string."""
    seed = os.urandom(40)
    handing = user.on_key(DpopKey(seed), http=user.http)
    sessions = {
        service: handing.get_session(SessionRequest(grant=grant, audience=service)).token
        for service in services
    }
    return _handed(seed, grant, sessions)


async def ahand_sessions(user: UserClient, grant: GrantReference, services: Sequence[str]) -> str:
    """`hand_sessions`, for `AsyncClient`."""
    seed = os.urandom(40)
    handing = user.on_key(DpopKey(seed), async_http=user.async_http)
    sessions = {
        service: (await handing.aget_session(SessionRequest(grant=grant, audience=service))).token
        for service in services
    }
    return _handed(seed, grant, sessions)


def parse_handed_sessions(text: str, source: str) -> HandedSessions:
    """Reads what either SDK handed; `source` names the setting in the error, which
    never shows its value."""
    handed = _parse(text)
    if handed is None:
        # Raised out of the parser's `except`: its error holds the secret.
        raise ConfigurationError(f"{source} is not what client.hand_sessions() gave")
    return handed


def _parse(text: str) -> HandedSessions | None:
    try:
        data = json.loads(text)
        key, sessions = data["key"], data["sessions"]
        grant = GrantReference(id=data["grant"]["id"], org=data["grant"]["org"])
        if not all(isinstance(it, str) for it in (key, grant.id, grant.org, *sessions.values())):
            return None
        seed = base64.urlsafe_b64decode(key + "=" * (-len(key) % 4))
        return HandedSessions(seed, grant, sessions)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None


class HandedUserClient(UserClient):
    """The user client of the process the sessions were handed to: it signs with
    them to their end, and never exchanges."""

    # A sandbox's only way out may be the proxy its environment names.
    _trust_env = True

    def __init__(self, handed: HandedSessions, sts_origin: str, **options: Any) -> None:
        super().__init__(sts_origin, lambda: None, key=DpopKey(handed.seed), **options)
        self._handed = handed

    def on_key(self, key: DpopKey, **_: Any) -> UserClient:
        raise ConfigurationError(
            "hand_sessions needs the credential of the grant's actor, not sessions handed to it"
        )

    def get_session(self, request: SessionRequest | None = None) -> Session:
        service = request.audience if request else None
        grant = request.grant if request else None
        if service is None or grant is None or grant.id != self._handed.grant.id:
            raise ConfigurationError(
                "a client with handed sessions only calls as its grant's subject"
            )
        token = self._handed.sessions.get(service)
        if token is None:
            raise ConfigurationError(
                f"no session was handed for {service}, only for: {', '.join(self._handed.sessions)}"
            )
        claims = session_claims(token)
        if claims["exp"] <= time.time():
            raise StsError(
                "invalid_grant", f"the session handed for {service} expired, and can't be renewed"
            )
        return Session(token, claims, float(claims["exp"]))

    async def aget_session(self, request: SessionRequest | None = None) -> Session:
        return self.get_session(request)
