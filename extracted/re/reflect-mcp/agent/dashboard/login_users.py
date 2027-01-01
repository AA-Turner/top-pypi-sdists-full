# @scry.entry
# id: code.dashboard-login-users~df869df7
# kind: code
# status: active
# weight: 0.85
# tags: ["topic:dashboard", "dashboard", "topic:auth", "auth",
#        "topic:session", "session", "topic:login", "login",
#        "users-yaml", "allowlist", "login-users",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The one answer to "may this address log in to the dashboard now"
#   (auth spec FR5). login_emails(secrets_dir) returns the lower-cased
#   addresses of the users that agent/secrets/users.yaml lists with the
#   `login` role; when that file yields none (missing, does not parse,
#   no login user) it reads the older reflect-dashboard.allowlist, and
#   when that is missing too it returns the empty set, so nobody may log
#   in. may_log_in(secrets_dir, email) is the membership test. The login
#   form (POST /login), the session reader (_session_email in
#   agent/dashboard/app.py, on every request and socket) and the check
#   login (agent/dashboard/check_login.py) all read through it, so an
#   address that can get a code can hold a session and no other can.
#   The files are parsed only when they changed: each call stats both
#   files (mtime in nanoseconds, size, inode) and reuses the last answer
#   when the stats are the same and the files were last written more
#   than RACY_NS (2 s) before that answer was read. An edit therefore
#   takes effect on the next request with no restart. Also: who may log
#   in, login allowlist, users.yaml reader for the dashboard, session
#   user lookup, removed user session refused, stat cache, racy
#   timestamp window, parse once, fail closed.
# rationale: >
#   Until 0.10.178 the login form read users.yaml through
#   agent.lib.users, the check login read it by its own path, and the
#   session reader did not read it at all, so a user taken out of the
#   file kept a session for up to 7 days (fault c of the auth spec).
#   design.dashboard-session-checks-users-file~c84a8ad6 requires one
#   function for all three and no parse on a request that follows no
#   edit.
# applies: >
#   changing who may log in to the dashboard, changing the session
#   reader, debugging a session refused after a users.yaml edit, adding
#   a caller that asks whether an address may log in
# seeded_questions:
#   - "Where does the dashboard decide whether an address may log in?"
#   - "Does the dashboard parse users.yaml on every request?"
#   - "Why is every dashboard session refused after I edited users.yaml?"
#   - "login_emails secrets_dir stat cache"
#   - "dashboard users.yaml allowlist fallback"
# depends_on:
#   - "design.dashboard-session-checks-users-file~c84a8ad6"
#   - "spec.reflect-dashboard-auth~708abf05"
# @scry.entry.end
# @scry.bind session-users design.dashboard-session-checks-users-file~c84a8ad6 items 2 to 5
"""Who may log in to the dashboard now: one read, parsed only on change.

Usage::

    from agent.dashboard import login_users
    login_users.may_log_in(secrets_dir, "person@example.com")
    login_users.login_emails(secrets_dir)      # frozenset of addresses
"""
from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path

USERS_FILE = "users.yaml"
ALLOWLIST_FILE = "reflect-dashboard.allowlist"

# A file written this recently may be written again without its mtime
# moving (the kernel stamps mtime from a clock that ticks every 1 to 10
# ms, and some filesystems keep whole seconds). An answer read inside
# this window of a file's mtime is not reused.
RACY_NS = 2_000_000_000

_Stat = tuple[int, int, int] | None          # (mtime_ns, size, inode)


@dataclass(frozen=True)
class _Answer:
    stats: tuple[_Stat, _Stat]               # users.yaml, the allowlist
    read_at_ns: int                          # clock time before the stats
    emails: frozenset[str]


_answers: dict[str, _Answer] = {}
_lock = threading.Lock()


def _stat(path: Path) -> _Stat:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size, st.st_ino)


def _settled(answer: _Answer) -> bool:
    """True when neither file was written close to when it was read."""
    return all(s is None or s[0] + RACY_NS <= answer.read_at_ns
               for s in answer.stats)


def _read(secrets_dir: Path) -> frozenset[str]:
    """Parse the files. users.yaml first, then the older allowlist."""
    from agent.lib import users
    found = users.login_emails(users_file=secrets_dir / USERS_FILE)
    if found:
        return frozenset(found)
    try:
        text = (secrets_dir / ALLOWLIST_FILE).read_text()
    except (OSError, UnicodeDecodeError):
        return frozenset()
    return frozenset(ln.strip().lower() for ln in text.splitlines()
                     if ln.strip() and not ln.startswith("#"))


def login_emails(secrets_dir: Path) -> frozenset[str]:
    """The addresses that may log in now, lower-cased.

    Empty when the users file is missing, does not parse or lists no
    login user and there is no allowlist file either: then nobody may
    log in and no session is valid.
    """
    secrets_dir = Path(secrets_dir)
    key = str(secrets_dir)
    read_at_ns = time.time_ns()
    stats = (_stat(secrets_dir / USERS_FILE), _stat(secrets_dir / ALLOWLIST_FILE))
    held = _answers.get(key)
    if held is not None and held.stats == stats and _settled(held):
        return held.emails
    answer = _Answer(stats, read_at_ns, _read(secrets_dir))
    with _lock:
        _answers[key] = answer
    return answer.emails


def may_log_in(secrets_dir: Path, email: str | None) -> bool:
    """True when ``email`` is a user who may log in now."""
    if not email:
        return False
    return email.strip().lower() in login_emails(secrets_dir)
