"""AccountRecords: the machine-wide record of which account each credential fingerprint belongs to."""

from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Callable
from .....foundation.durable import homedir
from .....foundation.durable.durable import (
    file_lock,
    now_iso,
    write_text_atomic)


#: How many token -> account records `record_account` keeps (newest win); as many as the
#: adoptions they vouch for (`_ADOPTIONS_KEPT`).
_ACCOUNTS_KEPT = 4096


def _accounts_path() -> Path:
    """Which account each credential fingerprint belongs to, machine-wide:
    `<state>/probe/credential-accounts.json`. Outside the outbox on purpose: outboxes are per
    rank and per `PROBE_OUTBOX_DIR`, while an account learned anywhere vouches everywhere.
    Ids only (team and user), never a token."""
    base = os.environ.get("XDG_STATE_HOME")
    root = Path(base) if base else homedir.home() / ".local" / "state"
    return root / "probe" / "credential-accounts.json"


def _update_records(
    path: Path, change: Callable[[dict], bool], *, kept: int, wait: bool = True
) -> bool:
    """Read-modify-write one of the small machine-wide records beside
    `credential-accounts.json`, under its lock, atomically, 0600. ``change`` edits the dict in
    place and answers whether anything changed; past ``kept`` entries the oldest (by ``at``)
    go. ``wait=False`` skips the write when another process holds the lock (evidence, not a
    delivery step: every rank of a distributed job must not queue behind one lock); returns
    False only then. Raises what the file system raised."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = path.with_suffix(".lock")
    if wait:
        guard = file_lock(lock)
    else:
        guard = _try_lock(lock)
    with guard as held:
        if held is False:
            return False
        try:
            records = json.loads(path.read_text())
        except (OSError, ValueError):
            records = {}
        if not isinstance(records, dict):
            records = {}
        if not change(records):
            return True
        if len(records) > kept:
            newest = sorted(records.items(), key=lambda kv: str((kv[1] or {}).get("at")))
            records = dict(newest[-kept:])
        write_text_atomic(path, json.dumps(records, indent=2) + "\n", mode=0o600)
    _RECORDS_CACHE.pop(str(path), None)
    return True


#: `_read_records` answers per path: (mtime_ns, size, records). A kick reads the adoptions
#: record on every write of a training loop; one stat is cheap, a parse per write is not.
_RECORDS_CACHE: dict[str, tuple[int, int, dict]] = {}


def _read_records(path: Path) -> dict:
    """``path``'s records, ``{}`` when none; bounded inside `home_look.use_bounded_home_reads` (`load_home_file`)."""
    from .....foundation.durable.home_look import load_home_file

    return load_home_file(path, lambda: _load_records(path), unread={})


def _load_records(path: Path) -> dict:
    """``path``'s records; raises the `OSError` of a read that failed (a missing file is ``{}``)."""
    try:
        stat = path.stat()
    except FileNotFoundError:
        return {}
    cached = _RECORDS_CACHE.get(str(path))
    if cached is not None and cached[0] == stat.st_mtime_ns and cached[1] == stat.st_size:
        return cached[2]
    try:
        records = json.loads(path.read_text())
    except (FileNotFoundError, ValueError):
        return {}
    records = records if isinstance(records, dict) else {}
    _RECORDS_CACHE[str(path)] = (stat.st_mtime_ns, stat.st_size, records)
    return records


def record_account(
    fingerprint: str | None,
    account: tuple[str, str] | None,
    *,
    scopes: "list[str] | None" = None,
    login_of: str | None = None,
) -> None:
    """Remember that the credential ``fingerprint`` is ``account`` (and its ``scopes`` when known), so
    its queued writes can follow a same-account re-login (#2041). ``login_of``: it was this
    machine's stored login for that server. Never raises: evidence, not a delivery step."""
    if not fingerprint or not account or not all(account):
        return
    entry: dict = {"customer_id": str(account[0]), "user_id": str(account[1]), "at": now_iso()}

    def change(records: dict) -> bool:
        before = records.get(fingerprint) or {}
        if scopes is not None:
            entry["scopes"] = sorted(str(s) for s in scopes)
        elif isinstance(before, dict) and isinstance(before.get("scopes"), list):
            entry["scopes"] = before["scopes"]  # a lookup without them keeps them
        if login_of:
            entry["login_of"] = str(login_of).rstrip("/")
        elif isinstance(before, dict) and before.get("login_of"):
            entry["login_of"] = before["login_of"]
        if {k: v for k, v in before.items() if k != "at"} == {
            k: v for k, v in entry.items() if k != "at"
        }:
            return False
        records[fingerprint] = entry
        return True

    try:
        _update_records(_accounts_path(), change, kept=_ACCOUNTS_KEPT)
    except Exception:  # noqa: BLE001 -- see docstring
        return


def recorded_account(fingerprint: str | None) -> tuple[str, str] | None:
    """The account `record_account` remembered for ``fingerprint``, or None."""
    if not fingerprint:
        return None
    entry = _read_records(_accounts_path()).get(fingerprint) or {}
    if isinstance(entry, dict) and entry.get("customer_id") and entry.get("user_id"):
        return str(entry["customer_id"]), str(entry["user_id"])
    return None


def was_login(fingerprint: str | None, base_url: str | None, account=None) -> bool:
    """Whether ``fingerprint`` was recorded as this machine's stored login for ``base_url``
    (`record_account`'s ``login_of``) and, with ``account``, as that account's: another
    context's login on the same server, or a previous login of another person, is not the
    login stored now."""
    from ....settings.hosted import is_same_service

    entry = _read_records(_accounts_path()).get(fingerprint or "") or {}
    login_of = entry.get("login_of") if isinstance(entry, dict) else None
    if not login_of or not is_same_service(str(login_of), base_url):
        return False
    return account is None or recorded_account(fingerprint) == tuple(account)


def has_other_login(account: tuple[str, str]) -> bool:
    """Whether another account than ``account`` was ever recorded as this machine's stored login
    (``login_of``), on any server. A sign-in only the setup wizard recorded carries no ``login_of``
    until a client uses it, so it is not seen before that."""
    return any(
        recorded_account(fingerprint) not in (None, tuple(account))
        for fingerprint, entry in _read_records(_accounts_path()).items()
        if isinstance(entry, dict) and entry.get("login_of")
    )


def recorded_scopes(fingerprint: str | None) -> "frozenset[str] | None":
    """The scopes `record_account` remembered for ``fingerprint``, or None when none were (an
    older release's record, or the wizard's)."""
    entry = _read_records(_accounts_path()).get(fingerprint or "") or {}
    scopes = entry.get("scopes") if isinstance(entry, dict) else None
    return frozenset(str(s) for s in scopes) if isinstance(scopes, list) else None
from probe.sdk.delivery.journal.item_locks import _try_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
