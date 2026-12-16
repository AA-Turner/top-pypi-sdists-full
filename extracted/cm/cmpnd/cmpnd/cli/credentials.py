"""On-disk storage of CLI credentials.

An API key is bound to one organization when it is minted, so reaching a
second org takes a second key. The store keeps one key per org per endpoint
and an ``active`` pointer naming the org whose key later commands use —
``cmpnd login --org`` adds a key, ``cmpnd org switch`` moves the pointer.

Layout: a single JSON file with entries keyed by endpoint URL, so prod and a
local server coexist without trampling each other.

    {
      "endpoints": {
        "https://platform.cmpnd.ai": {
          "active": "<org id>",
          "orgs": {
            "<org id>": {"api_key": "cmpnd_...", "org_name": "...",
                         "org_slug": "...", "saved_at": "...",
                         "admin": true}
          }
        }
      }
    }

``admin`` marks a key that ``cmpnd login --admin`` minted. serve approves that
sign-in only for a platform admin, so the key carries the admin scopes. The
mark only decides whether the CLI lists ``cmpnd admin``; serve still authorizes
every admin request. A record saved without the mark has none, so any other
login for the org clears it.

A file written before keys were stored per org held one ``api_key`` per
endpoint, with no org id. Reading it migrates each such entry in place: the
key becomes the endpoint's ``unresolved`` key and stays the one commands use
until its org is learned from ``GET /api/v1/auth/me`` (``bind_unresolved``),
at which point it moves under ``orgs`` like any other.

Path: ``$CMPND_CONFIG_DIR/credentials.json`` if set, else
``~/.config/cmpnd/credentials.json``. File mode 0600, parent dir 0700.

A file that cannot be read or parsed reads as empty. A caller that must not
go on in that case, because it is about to do something it cannot undo, asks
for a strict read, which raises ``CredentialsUnreadable`` instead.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cmpnd_ingest import endpoints


class CredentialsUnreadable(OSError, RuntimeError):
    """The credentials file exists, and the CLI cannot read or parse it.

    It is an ``OSError`` so callers that guard file access catch it, and a
    ``RuntimeError`` so the CLI prints it as an error instead of a traceback.
    """


@dataclass(frozen=True)
class StoredKey:
    """One stored key and the org it is bound to."""

    org_id: str
    api_key: str
    org_name: str | None = None
    org_slug: str | None = None
    saved_at: str | None = None
    admin: bool = False


def config_dir() -> Path:
    """The folder the saved logins share with the platform addresses the SDK keeps."""
    return endpoints.config_dir()


def credentials_path() -> Path:
    return config_dir() / "credentials.json"


def _normalize(endpoint: str) -> str:
    return endpoint.rstrip("/")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _migrate_entry(entry: Any) -> tuple[dict[str, Any] | None, bool]:
    """Return an endpoint entry in the per-org shape, and whether it changed.

    ``None`` means the entry is unusable and is dropped.
    """
    if not isinstance(entry, dict):
        return None, True
    if "orgs" in entry:
        orgs = entry.get("orgs")
        if not isinstance(orgs, dict):
            return None, True
        return entry, False
    key = entry.get("api_key")
    if not isinstance(key, str) or not key:
        return None, True
    unresolved: dict[str, Any] = {"api_key": key}
    if isinstance(entry.get("saved_at"), str):
        unresolved["saved_at"] = entry["saved_at"]
    return {"active": None, "orgs": {}, "unresolved": unresolved}, True


def _read_all(*, strict: bool = False, write_back: bool = True) -> dict[str, Any]:
    """Every stored entry.

    A file that exists and cannot be read or parsed reads as empty, unless
    ``strict``, which raises ``CredentialsUnreadable`` and leaves the file alone.
    ``write_back=False`` migrates legacy entries in memory only, for a reader
    that must work on a read-only config directory.
    """
    path = credentials_path()
    try:
        text: str | None = path.read_text()
    except UnicodeDecodeError:
        # Bytes that are not UTF-8 make the file unparseable, wherever they sit.
        text = None
    except FileNotFoundError:
        return {"endpoints": {}}
    except OSError as exc:
        if strict:
            raise CredentialsUnreadable(f"Could not read {path} ({exc}). Fix its permissions or remove it.") from exc
        return {"endpoints": {}}
    try:
        data = json.loads(text) if text is not None else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("endpoints"), dict):
        if strict:
            raise CredentialsUnreadable(f"Could not parse {path}. Repair it or remove it.")
        return {"endpoints": {}}
    migrated = False
    endpoints: dict[str, Any] = {}
    for endpoint, entry in data["endpoints"].items():
        new_entry, changed = _migrate_entry(entry)
        migrated = migrated or changed
        if new_entry is not None:
            endpoints[endpoint] = new_entry
    data["endpoints"] = endpoints
    if migrated and write_back:
        _write_all(data)
    return data


def _write_all(data: dict[str, Any]) -> None:
    path = credentials_path()
    # Pass mode=0o700 to mkdir so the directory is never readable to other
    # users on shared hosts, even briefly. umask still applies but cannot
    # add group/other bits we never granted. The follow-up chmod tightens
    # an existing directory that may have been created with a wider mode.
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        os.chmod(path.parent, 0o700)
    except OSError:
        pass
    # Write to a temp file in the same dir then rename, so a partial write
    # can't leave a half-baked credentials.json with permissive defaults.
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2))
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def _entry(data: dict[str, Any], endpoint: str) -> dict[str, Any] | None:
    entry = data["endpoints"].get(_normalize(endpoint))
    return entry if isinstance(entry, dict) else None


def _key_of(record: Any) -> str | None:
    if not isinstance(record, dict):
        return None
    key = record.get("api_key")
    return key if isinstance(key, str) and key else None


def _record_in_use(entry: dict[str, Any] | None) -> dict[str, Any] | None:
    """The record of the key commands use: the active org's, else the unresolved one."""
    if entry is None:
        return None
    active = entry.get("active")
    if isinstance(active, str):
        record = entry["orgs"].get(active)
        if _key_of(record):
            return record
    unresolved = entry.get("unresolved")
    return unresolved if _key_of(unresolved) else None


def load(endpoint: str) -> str | None:
    """The key commands use for ``endpoint``: the active org's, else the unresolved one."""
    return _key_of(_record_in_use(_entry(_read_all(), endpoint)))


def in_use_is_admin(endpoint: str) -> bool:
    """Whether the key commands use for ``endpoint`` came from ``cmpnd login --admin``.

    The parser asks before it parses anything, ``--help`` and ``--version``
    included, so this reads the local file and nothing else: no network, and no
    write, even to migrate a legacy entry, so a read-only config directory works.
    """
    record = _record_in_use(_entry(_read_all(write_back=False), endpoint))
    return bool(record and record.get("admin") is True)


def support_entry(endpoint: str) -> str | None:
    entry = _entry(_read_all(), endpoint)
    value = entry.get("support_entry") if entry else None
    return value if isinstance(value, str) and value else None


def save_support(endpoint: str, entry_id: str) -> None:
    data = _read_all()
    entry = data["endpoints"].setdefault(_normalize(endpoint), {"active": None, "orgs": {}})
    entry["support_entry"] = entry_id
    _write_all(data)


def clear_support(endpoint: str, entry_id: str) -> None:
    data = _read_all()
    entry = _entry(data, endpoint)
    if entry is not None and entry.get("support_entry") == entry_id:
        entry.pop("support_entry")
        _write_all(data)


def save(
    endpoint: str,
    api_key: str,
    *,
    org_id: str | None = None,
    org_name: str | None = None,
    org_slug: str | None = None,
    activate: bool = True,
    admin: bool = False,
) -> None:
    """Store ``api_key`` for ``endpoint`` and make it the one commands use.

    ``admin`` marks a key minted by ``cmpnd login --admin``; without it the
    record carries no mark, even where the key it replaces had one.

    With ``org_id`` the key is stored for that org (replacing any key already
    stored for it) and the org becomes active. ``activate=False`` stores it
    without moving the active pointer, unless the endpoint has no key in use
    at all. Without ``org_id`` the key is stored as the endpoint's unresolved
    key until ``bind_unresolved`` learns its org.
    """
    data = _read_all()
    endpoint = _normalize(endpoint)
    entry: dict[str, Any] = data["endpoints"].get(endpoint) or {"active": None, "orgs": {}}
    record: dict[str, Any] = {"api_key": api_key, "saved_at": _now()}
    if admin:
        record["admin"] = True
    if org_id is None:
        entry["unresolved"] = record
        entry["active"] = None
    else:
        if org_name is not None:
            record["org_name"] = org_name
        if org_slug is not None:
            record["org_slug"] = org_slug
        entry["orgs"][org_id] = record
        in_use = (isinstance(entry.get("active"), str) and entry["active"] in entry["orgs"]) or _key_of(
            entry.get("unresolved")
        )
        if activate or not in_use:
            entry["active"] = org_id
        if _key_of(entry.get("unresolved")) == api_key:
            entry.pop("unresolved", None)
    data["endpoints"][endpoint] = entry
    _write_all(data)


def unresolved_key(endpoint: str) -> str | None:
    """The migrated key whose org is not yet known, if any."""
    entry = _entry(_read_all(), endpoint)
    return _key_of(entry.get("unresolved")) if entry else None


def masked(api_key: str) -> str:
    """A key as it may be shown: its prefix and last four characters."""
    prefix, _, _ = api_key.partition("_")
    head = prefix + "_" if prefix and prefix != api_key else ""
    return f"{head}…{api_key[-4:]}"


def _in_use_is_unresolved(entry: dict[str, Any]) -> bool:
    active = entry.get("active")
    return not (isinstance(active, str) and _key_of(entry["orgs"].get(active))) and bool(
        _key_of(entry.get("unresolved"))
    )


def bind_unresolved(
    endpoint: str,
    api_key: str,
    org_id: str,
    org_name: str | None = None,
    org_slug: str | None = None,
) -> bool:
    """Record the org of the endpoint's unresolved key, if ``api_key`` is that key.

    Learning an org never removes a key's plaintext from the store and never
    changes the key commands use. Only ``login``, ``org leave``, an explicit
    ``org keys`` or ``org switch`` action, or a key the server refuses (401)
    may do either.

    When no other key is stored for the org, the unresolved key moves under
    ``orgs`` as that org's key (and stays the one in use if it was). When a
    different key is already stored for the org, both stay: the unresolved
    key keeps its place and only records the org it is bound to, so the
    lookup is not repeated, and the stored key is left untouched. The server
    keeps only a key's hash, so the store may hold its one plaintext copy.

    Returns whether ``api_key`` was the unresolved key.
    """
    data = _read_all()
    entry = _entry(data, endpoint)
    if entry is None or _key_of(entry.get("unresolved")) != api_key:
        return False
    existing_key = _key_of(entry["orgs"].get(org_id))
    if existing_key and existing_key != api_key:
        unresolved = entry["unresolved"]
        unresolved["org_id"] = org_id
        if org_name is not None:
            unresolved["org_name"] = org_name
        if org_slug is not None:
            unresolved["org_slug"] = org_slug
        _write_all(data)
        return True
    in_use = _in_use_is_unresolved(entry)
    unresolved = entry.pop("unresolved")
    if not existing_key:
        record: dict[str, Any] = {"api_key": api_key}
        if isinstance(unresolved.get("saved_at"), str):
            record["saved_at"] = unresolved["saved_at"]
        if unresolved.get("admin") is True:
            record["admin"] = True
        if org_name is not None:
            record["org_name"] = org_name
        if org_slug is not None:
            record["org_slug"] = org_slug
        entry["orgs"][org_id] = record
    if in_use:
        entry["active"] = org_id
    _write_all(data)
    return True


def bind_unresolved_org(endpoint: str, api_key: str, organization: Any) -> bool:
    """``bind_unresolved`` from an ``organization`` object as the API returns it.

    Reads ``id`` / ``name`` / ``slug`` off the ``organization`` block of
    ``GET /api/v1/auth/me`` (or an entry of ``/api/v1/auth/organizations``);
    anything without a string id binds nothing.
    """
    if not isinstance(organization, dict):
        return False
    org_id = organization.get("id")
    if not isinstance(org_id, str) or not org_id:
        return False
    name = organization.get("name")
    slug = organization.get("slug")
    return bind_unresolved(
        endpoint,
        api_key,
        org_id,
        name if isinstance(name, str) else None,
        slug if isinstance(slug, str) else None,
    )


def unresolved_org(endpoint: str) -> str | None:
    """The org recorded on the unresolved key, once a lookup has learned it."""
    entry = _entry(_read_all(), endpoint)
    unresolved = entry.get("unresolved") if entry else None
    if not _key_of(unresolved) or not isinstance(unresolved, dict):
        return None
    org_id = unresolved.get("org_id")
    return org_id if isinstance(org_id, str) and org_id else None


def drop_unresolved(endpoint: str, api_key: str, fallback: str | None = None) -> tuple[bool, str | None]:
    """Remove the endpoint's unresolved key if it is ``api_key`` (a key the server no longer accepts).

    When that key was the one in use, the active pointer moves as
    ``remove_org`` moves it: to ``fallback`` if a key is stored for it, else to
    any stored key, else nowhere. Returns whether it was dropped and the org
    the pointer moved to.
    """
    data = _read_all()
    entry = _entry(data, endpoint)
    if entry is None or _key_of(entry.get("unresolved")) != api_key:
        return False, None
    in_use = _in_use_is_unresolved(entry)
    entry.pop("unresolved")
    moved_to: str | None = None
    if in_use:
        moved_to = _fallback_org(entry, fallback)
        entry["active"] = moved_to
    _write_all(data)
    return True, moved_to


def _fallback_org(entry: dict[str, Any], fallback: str | None) -> str | None:
    remaining = [o for o, r in entry["orgs"].items() if _key_of(r)]
    if fallback in remaining:
        return fallback
    return remaining[0] if remaining else None


def _stored_key(org_id: str, record: Any) -> StoredKey | None:
    key = _key_of(record)
    if not key or not isinstance(record, dict):
        return None
    name = record.get("org_name")
    slug = record.get("org_slug")
    saved = record.get("saved_at")
    return StoredKey(
        org_id=org_id,
        api_key=key,
        org_name=name if isinstance(name, str) else None,
        org_slug=slug if isinstance(slug, str) else None,
        saved_at=saved if isinstance(saved, str) else None,
        admin=record.get("admin") is True,
    )


def stored_keys(endpoint: str, *, strict: bool = False) -> list[StoredKey]:
    """Every key stored for ``endpoint`` whose org is known.

    ``strict`` raises ``CredentialsUnreadable`` for a file that cannot be read
    or parsed, for a caller about to do something it cannot undo.
    """
    entry = _entry(_read_all(strict=strict), endpoint)
    if entry is None:
        return []
    out: list[StoredKey] = []
    for org_id, record in entry["orgs"].items():
        key = _stored_key(org_id, record)
        if key is not None:
            out.append(key)
    return out


def active_org(endpoint: str) -> str | None:
    """The org whose stored key commands use, when it is known."""
    entry = _entry(_read_all(), endpoint)
    if entry is None:
        return None
    active = entry.get("active")
    if isinstance(active, str) and _key_of(entry["orgs"].get(active)):
        return active
    # The unresolved key in use, once its org is recorded (a different key for
    # that org may also be stored; see bind_unresolved).
    if _in_use_is_unresolved(entry):
        org_id = entry["unresolved"].get("org_id")
        if isinstance(org_id, str) and org_id:
            return org_id
    return None


def switch(endpoint: str, org_id: str) -> bool:
    """Make ``org_id``'s stored key the one commands use. False if none is stored."""
    data = _read_all()
    entry = _entry(data, endpoint)
    if entry is None or not _key_of(entry["orgs"].get(org_id)):
        return False
    entry["active"] = org_id
    _write_all(data)
    return True


def remove_org(endpoint: str, org_id: str, fallback: str | None = None) -> tuple[bool, str | None]:
    """Drop the keys stored for ``org_id``, and move the active pointer off them.

    That includes an unresolved key whose recorded org is ``org_id``.

    When ``org_id`` was active, the pointer moves to ``fallback`` if a key is
    stored for it, else to any other stored key, else it is cleared. Returns
    whether a key was removed and, when the active org changed, the org it
    now points at (``None`` when cleared or unchanged).
    """
    data = _read_all()
    entry = _entry(data, endpoint)
    if entry is None:
        return False, None
    unresolved = entry.get("unresolved")
    drop_unresolved_key = isinstance(unresolved, dict) and unresolved.get("org_id") == org_id
    if org_id not in entry["orgs"] and not drop_unresolved_key:
        return False, None
    in_use_removed = entry.get("active") == org_id or (drop_unresolved_key and _in_use_is_unresolved(entry))
    entry["orgs"].pop(org_id, None)
    if drop_unresolved_key:
        entry.pop("unresolved", None)
    moved_to: str | None = None
    if in_use_removed:
        moved_to = _fallback_org(entry, fallback)
        entry["active"] = moved_to
    _write_all(data)
    return True, moved_to


def clear(endpoint: str) -> bool:
    """Remove every key stored for ``endpoint``."""
    data = _read_all()
    if data["endpoints"].pop(_normalize(endpoint), None) is None:
        return False
    _write_all(data)
    return True
