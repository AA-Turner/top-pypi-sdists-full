# @scry.entry
# id: code.dashboard-check-login~7029c3cc
# kind: code
# status: active
# weight: 0.85
# tags: ["topic:dashboard", "dashboard", "topic:auth", "auth",
#        "topic:live-check", "live-check", "check-login", "check-session",
#        "check-user", "topic:session", "session",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The check login of the reflect dashboard: the one user a wake may
#   hold a session as when it checks a page on the running dashboard
#   (port 8790). The user is check@reflect.invalid (CHECK_EMAIL) and must
#   be listed in agent/secrets/users.yaml with the `login` role. issue()
#   signs its session cookie, good for one hour at most, refuses any
#   other user, and puts the user on dash-react T1 (START_WEBLABS).
#   The dashboard's session reader refuses a session of any user who
#   is not listed with `login` now, the check user included
#   (agent/dashboard/login_users.py). session_allowed() is its two extra
#   tests for a check session: the cookie has no more than an hour left,
#   and the request came over loopback (Host is 127.0.0.1, localhost or
#   ::1 and no proxy header such as cf-connecting-ip), so the cookie
#   does not work through the tunnel.
#   reset_state() removes everything stored under the check user (weblab
#   overrides, settings, inbox read set). The login form never sends the
#   check user a code. CLI: `reflect console check-session` and
#   `reflect console check-reset`. Also: check login, check user, live
#   check session, loopback-only session, issue session cookie,
#   check@reflect.invalid, made-up live-check users, reflect dash
#   check-session.
# rationale: >
#   Until 2026-12-17 wakes signed cookies for made-up
#   *-live-check@reflect.invalid users with the session secret, which
#   nothing authorised and which left one weblab entry per unit. The
#   originator chose one named check user and one command that issues
#   its session (answer d, 2026-12-17).
# applies: >
#   live-checking a dashboard page as a wake, logging in to the running
#   dashboard without a person, changing who may hold a dashboard
#   session, cleaning up state a live check left
# seeded_questions:
#   - "How does a wake log in to the running dashboard for a live check?"
#   - "Which user may a track hold a dashboard session as?"
#   - "Why is my check session refused through the tunnel?"
#   - "reflect console check-session"
#   - "check@reflect.invalid users.yaml"
# @scry.entry.end
"""The dashboard's check login: one named user for live checks.

A wake has no login. This module is the one way it may hold a session
on the running dashboard: as :data:`CHECK_EMAIL`, for an hour at most,
over loopback only.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from agent.dashboard import login_users as _login_users
from agent.dashboard import session_cookie as _sc
from agent.dashboard import user_settings as _settings
from agent.dashboard import weblab as _wl

CHECK_EMAIL = "check@reflect.invalid"
MAX_TTL_S = 3600
# Treatments the check user is put on when a session is issued.
START_WEBLABS: dict[str, str] = {"dash-react": "T1"}

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
# A request that came through a proxy (the Cloudflare tunnel) carries one.
_PROXY_HEADERS = ("cf-connecting-ip", "cf-ray", "x-forwarded-for",
                  "x-real-ip", "forwarded")
_CLOCK_SLACK_S = 60


class CheckLoginRefused(Exception):
    """issue() will not sign this session; the message says why."""


@dataclass(frozen=True)
class CheckSession:
    user: str
    name: str          # the cookie's name
    value: str         # the cookie's value
    expires_at: int    # epoch seconds

    @property
    def cookie(self) -> str:
        return f"{self.name}={self.value}"


def is_check_user(email: str | None) -> bool:
    return bool(email) and email.strip().lower() == CHECK_EMAIL


def registered(secrets_dir: Path) -> bool:
    """True when the check user may log in now.

    Asked of agent/dashboard/login_users.py, the same read as the login
    form and the session reader: users.yaml lists the check user with
    the `login` role.
    """
    return _login_users.may_log_in(secrets_dir, CHECK_EMAIL)


def issue(root: Path, *, user: str = CHECK_EMAIL, ttl_s: int = MAX_TTL_S,
          now: float | None = None) -> CheckSession:
    """Sign a session cookie for the check user.

    Raises :class:`CheckLoginRefused` for any other user, for a lifetime
    outside 1..MAX_TTL_S seconds, when users.yaml does not list the
    check user with `login`, or when the box has no session secret.
    """
    root = Path(root)
    if not is_check_user(user):
        raise CheckLoginRefused(
            f"sessions are issued for {CHECK_EMAIL} only; signing a session "
            "for any other user is not allowed")
    if not 1 <= int(ttl_s) <= MAX_TTL_S:
        raise CheckLoginRefused(
            f"a check session lasts 1 to {MAX_TTL_S} seconds, not {ttl_s}")
    if not registered(root / "agent" / "secrets"):
        raise CheckLoginRefused(
            f"{CHECK_EMAIL} is not in agent/secrets/users.yaml with the "
            "`login` role; add it there to allow the check login")
    secret = _sc.read_secret(root / "agent" / "secrets")
    if not secret:
        raise CheckLoginRefused(
            f"no session secret at agent/secrets/{_sc.SECRET_FILE}")
    # Write only when something differs: the running dashboard writes the
    # same file, and the two processes share no lock.
    if any(_wl.user_overrides(root, CHECK_EMAIL).get(k) != v
           for k, v in START_WEBLABS.items()):
        _wl.set_overrides(root, CHECK_EMAIL, dict(START_WEBLABS))
    expires_at = int((time.time() if now is None else now) + int(ttl_s))
    return CheckSession(user=CHECK_EMAIL, name=_sc.COOKIE_NAME,
                        value=_sc.sign(secret, CHECK_EMAIL, expires_at),
                        expires_at=expires_at)


def _host_name(host_header: str) -> str:
    h = host_header.strip().lower()
    if h.startswith("["):                 # [::1]:8790
        return h[1:].split("]", 1)[0]
    return h.rsplit(":", 1)[0] if ":" in h else h


def is_loopback_request(conn) -> bool:
    """True for a request made on this box, not through a proxy.

    ``conn`` is a Starlette Request or WebSocket. The tunnel also
    connects from 127.0.0.1, so the peer address alone does not tell;
    the Host header and the proxy headers do.
    """
    headers = conn.headers
    if _host_name(headers.get("host", "")) not in _LOOPBACK_HOSTS:
        return False
    if any(headers.get(h) for h in _PROXY_HEADERS):
        return False
    client = getattr(conn, "client", None)
    return client is None or client.host in _LOOPBACK_HOSTS


def session_allowed(conn, expires_at: float, now: float | None = None) -> bool:
    """The check user's extra rules for a session on this request.

    The session reader has already found the check user in the users
    file with `login`, as it does for every user. On top of that a check
    session has an hour at most left and came over loopback.
    """
    now = time.time() if now is None else now
    if expires_at - now > MAX_TTL_S + _CLOCK_SLACK_S:
        return False                      # not issued by issue()
    return is_loopback_request(conn)


def reset_state(root: Path) -> dict[str, bool]:
    """Remove everything stored under the check user.

    Returns which stores held something: weblabs, settings, inbox_reads,
    thread_pins.
    """
    from agent.dashboard.core import inbox as _inbox
    from agent.dashboard.core import thread_pins as _pins
    from agent.dashboard.core.paths import ProjectPaths
    root = Path(root)
    reads = ProjectPaths(root).read_receipts
    return {
        "weblabs": _wl.clear_user(root, CHECK_EMAIL),
        "settings": _settings.clear_user(root, CHECK_EMAIL),
        "inbox_reads": _inbox.forget_user(reads, CHECK_EMAIL),
        "thread_pins": _pins.forget_user(_pins.path(root), CHECK_EMAIL),
    }
