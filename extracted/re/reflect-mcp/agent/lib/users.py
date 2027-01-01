"""
users.py — per-box user registry backed by agent/secrets/users.yaml.

Replaces `agent/secrets/reflect-dashboard.allowlist` as the single
source of truth for login authorisation and inbox email recipients.

Design: design.inbox-email-reply~ed4e99ea §1

Schema of users.yaml:
    version: 1
    users:
      - email: <address>
        roles: [login, inbox]
    groups: {}   # optional overrides; derived from roles when empty

Roles:
    login  — allowed to log into the dashboard via OTP
    inbox  — receives inbox notification emails; may send replies

Groups: a group named X is the set of emails of all users whose roles
list contains X, unless overridden by an explicit list under groups.X.

Privacy: this module never logs, prints, or exposes individual email
addresses except through the opaque set/bool return values.
"""

from __future__ import annotations

from pathlib import Path

from agent.lib.root import resolve_project_root


def _users_file() -> Path:
    """Return the path to users.yaml in the project root.

    Uses resolve_project_root() so REFLECT_PROJECT, REFLECT_ROOT, cwd
    walk-up, and file-relative fallback all behave consistently.
    """
    root = resolve_project_root()
    return root / "agent" / "secrets" / "users.yaml"


# ---------------------------------------------------------------------------
# Internal loader
# ---------------------------------------------------------------------------

def _load(users_file: Path | None = None) -> dict:
    """Load and return the raw users.yaml structure, or a minimal default.

    ``users_file`` names the file to read; the default is the project
    root's agent/secrets/users.yaml.
    """
    try:
        import yaml
    except ImportError:
        return {"version": 1, "users": [], "groups": {}}
    try:
        data = yaml.safe_load((users_file or _users_file()).read_text()) or {}
        if not isinstance(data, dict):
            return {"version": 1, "users": [], "groups": {}}
        return data
    except Exception:  # noqa: BLE001 — covers OSError, yaml.YAMLError, etc.
        return {"version": 1, "users": [], "groups": {}}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def read_users() -> dict:
    """Return the full parsed users.yaml structure.

    Returns a dict with keys: version, users (list of dicts), groups (dict).
    Returns a minimal valid structure if the file is absent or unreadable.
    """
    return _load()


def login_emails(*, users_file: Path | None = None) -> set[str]:
    """Return the set of email addresses that have the 'login' role.

    These addresses are allowed to log into the reflect dashboard via OTP.
    Returns an empty set if users.yaml is absent or does not parse.
    ``users_file`` reads another users.yaml than the project root's. The
    dashboard does not call this directly: it asks
    agent/dashboard/login_users.py, which passes its own secrets
    directory, adds the allowlist fallback and parses only on change.
    """
    data = _load(users_file)
    return {
        u["email"].strip().lower()
        for u in data.get("users", [])
        if isinstance(u, dict)
        and isinstance(u.get("email"), str)
        and "login" in (u.get("roles") or [])
    }


def inbox_emails(*, users_file: Path | None = None) -> set[str]:
    """Return the set of email addresses in the 'inbox' group.

    By default this is the set of users with the 'inbox' role. An explicit
    list under groups.inbox overrides the derived set (see design §1.1).
    Returns an empty set if users.yaml is absent. ``users_file`` reads
    another users.yaml than the project root's (the dashboard passes its
    own secrets directory).
    """
    data = _load(users_file)

    # Check for explicit override
    groups = data.get("groups") or {}
    if isinstance(groups, dict) and isinstance(groups.get("inbox"), list):
        return {str(e).strip().lower() for e in groups["inbox"] if e}

    # Derive from roles
    return {
        u["email"].strip().lower()
        for u in data.get("users", [])
        if isinstance(u, dict)
        and isinstance(u.get("email"), str)
        and "inbox" in (u.get("roles") or [])
    }


def has_role(email: str, role: str, *, users_file: Path | None = None) -> bool:
    """Return True if the given email address has the specified role.

    Case-insensitive match on the email address. Returns False if users.yaml
    is absent or the user is not found. ``users_file`` reads another
    users.yaml than the project root's (the dashboard passes its own
    secrets directory).
    """
    email_lc = email.strip().lower()
    data = _load(users_file)
    for u in data.get("users", []):
        if (
            isinstance(u, dict)
            and isinstance(u.get("email"), str)
            and u["email"].strip().lower() == email_lc
            and role in (u.get("roles") or [])
        ):
            return True
    return False
