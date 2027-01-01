"""The `ovok.session` namespace: the current user session and the accounts saved on this client."""

from __future__ import annotations

from collections.abc import Callable

from ovok_sdk.auth.saved_accounts_store import SavedAccount
from ovok_sdk.auth.session import Session
from ovok_sdk.auth.user_session import SessionChangeListener, UserSession
from ovok_sdk.errors import OvokAccountError, OvokConfigError, OvokError, OvokErrorDetails
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions

CURRENT_SESSION_PATH = "auth/session/current"
UNAUTHORIZED = 401


class SavedAccountsResource:
    """The accounts signed in to on this client; access it as `ovok.session.saved_accounts`.

    Every sign-in saves its account under `ovok:<tenant_code>:saved-accounts` in `storage`.

    Args:
        http: The client's HTTP client.
        session: The user session; None for a machine client.
    """

    def __init__(self, http: HttpClient, session: UserSession | None) -> None:
        self._http = http
        self._session = session

    def list(self) -> list[SavedAccount]:
        """List the saved accounts, newest first.

        Returns:
            The accounts, with the signed-in one marked `active`.

        Raises:
            OvokConfigError: The client signs in with `client_secret`.
        """
        return self._user_session().list_saved_accounts()

    def switch(self, account_id: str) -> None:
        """Make a saved account the signed-in one.

        Args:
            account_id: The account's `id`, its profile reference.

        Raises:
            OvokAccountError: The account is not saved, or its session expired.
            OvokConfigError: The client signs in with `client_secret`.
        """
        self._user_session().switch_saved_account(account_id)

    def remove(self, account_id: str, *, options: RequestOptions | None = None) -> None:
        """Sign a saved account out on the server and forget it.

        Removing the signed-in account switches to the next live one, or signs out.

        Args:
            account_id: The account's `id`, its profile reference.
            options: Per-request options; `timeout` overrides the client's.

        Raises:
            OvokAccountError: The account is not saved.
            OvokConfigError: The client signs in with `client_secret`.
            OvokError: The server could not end the account's session.
        """
        session = self._user_session()
        account = session.get_saved_account(account_id)
        if account is None:
            raise OvokAccountError("account_not_found")
        if not account.expired:
            self._end_on_server(session.for_saved_account(account.session), options=options)
        session.remove_saved_account(account_id)

    def _end_on_server(self, isolated: UserSession, *, options: RequestOptions | None = None) -> None:
        try:
            self._http.with_credentials(isolated).delete(CURRENT_SESSION_PATH, options=options)
        except OvokError as error:
            already_ended = error.status == UNAUTHORIZED or isolated.current() is None
            if not already_ended:
                raise

    def _user_session(self) -> UserSession:
        if self._session is None:
            raise OvokConfigError(OvokErrorDetails("Saved accounts need a user session."))
        return self._session


class SessionResource:
    """The current user session and the accounts saved on this client.

    Created by `Ovok`; access it as `ovok.session`.

    Args:
        http: The client's HTTP client.
        session: The user session; None for a machine client.
    """

    def __init__(self, http: HttpClient, session: UserSession | None) -> None:
        self._session = session
        self.saved_accounts = SavedAccountsResource(http, session)

    def current(self) -> Session | None:
        """Return the stored session.

        Returns:
            The session, or None when no user is signed in or the client is a machine client.
        """
        return None if self._session is None else self._session.current()

    def on_change(self, listener: SessionChangeListener) -> Callable[[], None]:
        """Call `listener` with the new session, or None, on sign-in, account switch and sign-out.

        Args:
            listener: Called with the session that is now current.

        Returns:
            A function that stops the calls; for a machine client it does nothing.
        """
        return (lambda: None) if self._session is None else self._session.on_change(listener)
