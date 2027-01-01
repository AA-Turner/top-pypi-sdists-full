"""The accounts a user has signed in to on this client, kept in `OvokStorage`."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from typing import Any

from ovok_sdk.auth.session import OvokReference, Session
from ovok_sdk.auth.session_store import session_from_json, session_to_json
from ovok_sdk.storage import OvokStorage

SAVED_ACCOUNTS_KEY = "ovok:{tenant_code}:saved-accounts"


@dataclass(frozen=True)
class SavedAccount:
    """An account signed in to on this client, without its tokens.

    Attributes:
        id: The account's profile reference, such as `Patient/123`.
        profile: The account's profile.
        project: The project the account signed in to.
        active: Whether it is the account signed in now.
        expired: Whether its session ended; signing in again renews it.
    """

    id: str
    profile: OvokReference
    project: OvokReference
    active: bool
    expired: bool


@dataclass(frozen=True)
class StoredSavedAccount:
    """A saved account's session and whether it has expired.

    Attributes:
        session: The account's last session; its tokens are empty once it expired.
        expired: Whether the session ended.
    """

    session: Session
    expired: bool

    @property
    def account_id(self) -> str:
        """The account's profile reference."""
        return self.session.profile.reference


class SavedAccountsStore:
    """Keeps saved accounts as JSON in the TypeScript SDK's shape, newest first.

    Args:
        storage: Where the accounts are kept.
        key: Storage key of the accounts.
    """

    def __init__(self, storage: OvokStorage, key: str) -> None:
        self._storage = storage
        self._key = key

    @classmethod
    def for_tenant(cls, storage: OvokStorage, tenant_code: str) -> SavedAccountsStore:
        """One key per tenant, next to the tenant's session."""
        return cls(storage, SAVED_ACCOUNTS_KEY.format(tenant_code=tenant_code))

    def list(self, active_account_id: str | None) -> list[SavedAccount]:
        """List the saved accounts, marking `active_account_id` active."""
        return [_summary(account, active_account_id) for account in self._read()]

    def get(self, account_id: str) -> StoredSavedAccount | None:
        """Return the saved account `account_id`, or None."""
        return next((account for account in self._read() if account.account_id == account_id), None)

    def save(self, session: Session) -> None:
        """Save `session` as a live account, replacing the same account or adding it first."""
        saved = StoredSavedAccount(session, expired=False)
        accounts = self._read()
        index = next((i for i, account in enumerate(accounts) if account.account_id == saved.account_id), None)
        if index is None:
            accounts.insert(0, saved)
        else:
            accounts[index] = saved
        self._write(accounts)

    def mark_expired(self, account_id: str) -> None:
        """Forget the tokens of `account_id` and mark it expired."""
        self._write([_expired(account) if account.account_id == account_id else account for account in self._read()])

    def remove(self, account_id: str) -> None:
        """Forget `account_id`."""
        self._write([account for account in self._read() if account.account_id != account_id])

    def _read(self) -> list[StoredSavedAccount]:
        raw = self._storage.get_item(self._key)
        try:
            value = [] if raw is None else json.loads(raw)
        except ValueError:
            return []
        return [account for account in map(_stored_from_json, value) if account] if isinstance(value, list) else []

    def _write(self, accounts: list[StoredSavedAccount]) -> None:
        if accounts:
            self._storage.set_item(self._key, json.dumps([_stored_to_json(account) for account in accounts]))
        else:
            self._storage.remove_item(self._key)


def _summary(account: StoredSavedAccount, active_account_id: str | None) -> SavedAccount:
    session = account.session
    active = account.account_id == active_account_id
    return SavedAccount(account.account_id, session.profile, session.project, active, account.expired)


def _expired(account: StoredSavedAccount) -> StoredSavedAccount:
    return StoredSavedAccount(replace(account.session, access_token="", refresh_token=None), expired=True)


def _stored_to_json(account: StoredSavedAccount) -> dict[str, Any]:
    return {"session": session_to_json(account.session), "expired": account.expired}


def _stored_from_json(value: Any) -> StoredSavedAccount | None:
    if not isinstance(value, dict) or not isinstance(value.get("expired"), bool):
        return None
    session = session_from_json(value.get("session"))
    return None if session is None else StoredSavedAccount(session, value["expired"])
