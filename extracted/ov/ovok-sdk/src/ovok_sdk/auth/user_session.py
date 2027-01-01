"""The signed-in user's session and its token refresh."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any

from ovok_sdk.auth.saved_accounts_store import SavedAccount, SavedAccountsStore, StoredSavedAccount
from ovok_sdk.auth.session import Session, session_after_refresh, session_from_login
from ovok_sdk.auth.session_store import SessionStore
from ovok_sdk.auth.single_flight import SingleFlight
from ovok_sdk.auth.token_endpoint import TokenEndpoint
from ovok_sdk.clock import Clock, epoch_ms
from ovok_sdk.config import OvokSettings, UnauthenticatedReason
from ovok_sdk.errors import OvokAccountError, OvokError
from ovok_sdk.storage import MemoryStorage

REFRESH_TOKEN_GRANT = "refresh_token"
REJECTED_REFRESH_STATUSES = frozenset({400, 401, 403})
ISOLATED_SESSION_KEY = "ovok:isolated-session"

SessionChangeListener = Callable[[Session | None], None]


class UserSession:
    """The signed-in user's tokens, kept in storage and refreshed a minute before they expire.

    Args:
        store: Where the session is kept.
        endpoint: The OAuth token endpoint used to refresh.
        settings: The client's settings.
        clock: Current time in epoch milliseconds.
        saved_accounts: Where the accounts signed in to are kept; None keeps none.
    """

    def __init__(
        self,
        store: SessionStore,
        endpoint: TokenEndpoint,
        settings: OvokSettings,
        clock: Clock = epoch_ms,
        saved_accounts: SavedAccountsStore | None = None,
    ) -> None:
        self._store = store
        self._endpoint = endpoint
        self._settings = settings
        self._clock = clock
        self._saved_accounts = saved_accounts
        self._flight: SingleFlight[bool] = SingleFlight()
        self._listeners: list[SessionChangeListener] = []

    def current(self) -> Session | None:
        """Return the stored session, or None when no one is signed in."""
        return self._store.load()

    def begin(self, tokens: Mapping[str, Any]) -> Session:
        """Start a session from a sign-in response and notify listeners.

        Args:
            tokens: The camelCase body of an Ovok sign-in route.

        Returns:
            The new session.
        """
        session = session_from_login(tokens, self._clock())
        self._save(session)
        self._notify_change(session)
        return session

    def end(self) -> None:
        """Delete the session, forget its saved account and notify listeners."""
        current = self.current()
        self._store.clear()
        if current is not None and self._saved_accounts is not None:
            self._saved_accounts.remove(current.profile.reference)
        self._notify_change(None)

    def on_change(self, listener: SessionChangeListener) -> Callable[[], None]:
        """Call `listener` with the session whenever someone signs in, switches account or is signed out.

        Returns:
            A function that stops the calls.
        """
        self._listeners.append(listener)

        def stop() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return stop

    def list_saved_accounts(self) -> list[SavedAccount]:
        """List the saved accounts; the signed-in account is saved first if it is missing."""
        current = self.current()
        current_id = None if current is None else current.profile.reference
        if self._saved_accounts is None:
            return []
        accounts = self._saved_accounts.list(current_id)
        if current is not None and not any(account.active for account in accounts):
            self._saved_accounts.save(current)
            return self._saved_accounts.list(current_id)
        return accounts

    def get_saved_account(self, account_id: str) -> StoredSavedAccount | None:
        """Return the saved account `account_id`, or None."""
        return None if self._saved_accounts is None else self._saved_accounts.get(account_id)

    def switch_saved_account(self, account_id: str) -> None:
        """Make the saved account `account_id` the signed-in one.

        Raises:
            OvokAccountError: The account is not saved, or its session expired.
        """
        account = self._live_saved_account(account_id)
        current = self.current()
        if current is not None and current.profile.reference == account_id:
            return
        self._store.save(account.session)
        self._notify_change(account.session)

    def remove_saved_account(self, account_id: str) -> None:
        """Forget the saved account `account_id`; removing the signed-in one switches to the next live account.

        Raises:
            OvokAccountError: The account is not saved.
        """
        if self.get_saved_account(account_id) is None:
            raise OvokAccountError("account_not_found")
        current = self.current()
        was_active = current is not None and current.profile.reference == account_id
        if was_active:
            self._store.clear()
        if self._saved_accounts is not None:
            self._saved_accounts.remove(account_id)
        if was_active:
            self._switch_to_next_account()

    def for_saved_account(self, session: Session) -> UserSession:
        """A session of its own for a saved account, kept in memory and never signing the client out."""
        store = SessionStore(MemoryStorage(), ISOLATED_SESSION_KEY)
        store.save(session)
        return UserSession(store, self._endpoint, replace(self._settings, on_unauthenticated=_ignore), self._clock)

    def access_token(self) -> str | None:
        """Return the access token, refreshing it first when it is stale; None when signed out."""
        if self._needs_refresh(self.current()):
            self.refresh()
        session = self.current()
        return None if session is None else session.access_token

    def refresh(self) -> bool:
        """Exchange the refresh token for new tokens.

        A refused refresh signs the user out and calls `on_unauthenticated`.

        Returns:
            True when the session was refreshed; False when there is nothing to refresh
            or the refresh was refused.

        Raises:
            OvokError: The refresh failed for another reason, such as an outage.
        """
        return self._flight.run(self._exchange_refresh_token)

    def _needs_refresh(self, session: Session | None) -> bool:
        return session is not None and session.refresh_token is not None and session.is_stale_at(self._clock())

    def _exchange_refresh_token(self) -> bool:
        session = self.current()
        if session is None or session.refresh_token is None:
            return False
        try:
            response = self._endpoint.request(self._refresh_form(session.refresh_token))
        except OvokError as error:
            return self._sign_out_if_rejected(error)
        self._save(session_after_refresh(session, response, self._clock()))
        return True

    def _save(self, session: Session) -> None:
        self._store.save(session)
        if self._saved_accounts is not None:
            self._saved_accounts.save(session)

    def _notify_change(self, session: Session | None) -> None:
        for listener in tuple(self._listeners):
            listener(session)

    def _live_saved_account(self, account_id: str) -> StoredSavedAccount:
        account = self.get_saved_account(account_id)
        if account is None:
            raise OvokAccountError("account_not_found")
        if account.expired:
            raise OvokAccountError("account_expired")
        return account

    def _switch_to_next_account(self) -> None:
        accounts = [] if self._saved_accounts is None else self._saved_accounts.list(None)
        next_account = next((account for account in accounts if not account.expired), None)
        if next_account is None:
            self._notify_change(None)
        else:
            self.switch_saved_account(next_account.id)

    def _sign_out_if_rejected(self, error: OvokError) -> bool:
        """Only a refused refresh token signs the user out; an outage keeps the session for a later retry."""
        if error.status not in REJECTED_REFRESH_STATUSES:
            raise error
        current = self.current()
        if current is not None and self._saved_accounts is not None:
            self._saved_accounts.mark_expired(current.profile.reference)
        self._store.clear()
        self._notify_change(None)
        self._settings.on_unauthenticated(UnauthenticatedReason(status=error.status))
        return False

    def _refresh_form(self, refresh_token: str) -> dict[str, str]:
        client = {} if self._settings.client_id is None else {"client_id": self._settings.client_id}
        return {"grant_type": REFRESH_TOKEN_GRANT, "refresh_token": refresh_token, **client}


def _ignore(_reason: UnauthenticatedReason) -> None:
    return None
