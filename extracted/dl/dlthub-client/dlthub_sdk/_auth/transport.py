"""Transport: the only layer that touches the generated auth client.

Each method is one request and one result. Nothing here loops, sleeps, prints,
or opens a browser. The caller drives a device flow, because only the caller
knows how long a person waits.
"""

from __future__ import annotations

# Python internals
from collections.abc import Callable
from typing import Any, TypeVar

# Other libraries
import httpx

# Current package
from dlthub_sdk._auth.types import DeviceFlowStart, Pending, Tokens
from dlthub_sdk._gen.auth.api.default import (
    issue_authorization_url_session,
    issue_device_code_session,
    issue_swap_code_session,
    redeem_authorization_code_session,
    redeem_device_code_session,
    refresh_session,
)
from dlthub_sdk._gen.auth.client import Client as AuthClient
from dlthub_sdk._gen.auth.errors import UnexpectedStatus
from dlthub_sdk._gen.auth.models import (
    IssueAuthorizationUrlSessionRequest,
    IssueAuthorizationUrlSessionResponse,
    IssueDeviceCodeSessionResponse,
    IssueSwapCodeSessionRequest,
    IssueSwapCodeSessionResponse,
    RedeemAuthorizationCodeSessionRequest,
    RedeemDeviceCodeSessionRequest,
    RefreshSessionRequest,
    RefreshSessionResponse,
    UserSessionResponse,
)
from dlthub_sdk.errors import (
    ApiError,
    BadRequest,
    ClientUpdate,
    ConnectionFailed,
    InvalidResponse,
    NotAuthenticated,
    ServerError,
    TransportTimeout,
)

T = TypeVar("T")

#: While a device code is neither approved nor rejected the service answers 403,
#: which the generated client raises because no model is declared for it.
_PENDING_STATUS = 403


class AuthTransport:
    """Calls to the auth service. It holds no token, because these calls get one."""

    def __init__(
        self,
        base_url: str,
        *,
        headers: dict[str, str] | None = None,
        verify_ssl: bool = True,
    ) -> None:
        """Build a transport against one auth service.

        Args:
            base_url: The base URL of the auth service.
            headers: Headers sent with every request. The caller owns them, and
                the SDK adds nothing of its own.
            verify_ssl: Whether to verify the certificate of the service.
        """
        self._client_update: ClientUpdate | None = None
        # Undeclared statuses must raise rather than parse to None, so the
        # device flow's pending 403 stays distinguishable from a failure.
        self._client = AuthClient(
            base_url=base_url,
            headers=headers or {},
            verify_ssl=verify_ssl,
            raise_on_unexpected_status=True,
            httpx_args={"event_hooks": {"response": [self._record_client_update]}},
        )

    def device_flow_start(self) -> DeviceFlowStart:
        """Begin a device-code login.

        Returns:
            The codes and URLs to show a person, and how often to poll.

        Raises:
            ApiError: The service refused to start a flow.
        """
        parsed = self._unwrap(
            self._call(
                lambda: issue_device_code_session.sync_detailed(client=self._client)
            ),
            IssueDeviceCodeSessionResponse,
        )
        return DeviceFlowStart(
            device_code=parsed.device_code,
            user_code=parsed.user_code,
            verification_uri=parsed.verification_uri,
            verification_uri_complete=parsed.verification_uri_complete,
            interval=parsed.interval,
        )

    def device_flow_complete(self, *, device_code: str) -> Tokens | Pending:
        """Ask once whether a person approved the device code.

        Args:
            device_code: From :meth:`device_flow_start`.

        Returns:
            The tokens after the approval, or
            :class:`~dlthub_sdk._auth.types.Pending` before it.

        Raises:
            ApiError: The code was rejected, or has expired.
        """
        resp = self._call_pollable(
            lambda: redeem_device_code_session.sync_detailed(
                client=self._client,
                body=RedeemDeviceCodeSessionRequest(device_code=device_code),
            ),
        )
        if isinstance(resp, Pending):
            return resp
        login = self._unwrap(resp, UserSessionResponse)
        return Tokens(access_token=login.jwt, refresh_token=login.refresh_token)

    def auth_code_start(
        self, *, redirect_uri: str, code_challenge: str, state: str
    ) -> str:
        """Ask for the authorization URL that the browser opens.

        Args:
            redirect_uri: Where the browser comes back to.
            code_challenge: The PKCE challenge.
            state: Opaque value echoed back, to tie the callback to this attempt.

        Returns:
            The absolute authorization URL.

        Raises:
            ApiError: The service refused to start a flow.
        """
        parsed = self._unwrap(
            self._call(
                lambda: issue_authorization_url_session.sync_detailed(
                    client=self._client,
                    body=IssueAuthorizationUrlSessionRequest(
                        redirect_uri=redirect_uri,
                        code_challenge=code_challenge,
                        state=state,
                    ),
                )
            ),
            IssueAuthorizationUrlSessionResponse,
        )
        return parsed.authorization_url

    def auth_code_exchange(self, *, code: str, code_verifier: str) -> Tokens:
        """Exchange an authorization code for tokens.

        Args:
            code: The code that the callback carried.
            code_verifier: The PKCE verifier matching the challenge.

        Returns:
            The tokens.

        Raises:
            ApiError: The code or verifier was rejected.
        """
        login = self._unwrap(
            self._call(
                lambda: redeem_authorization_code_session.sync_detailed(
                    client=self._client,
                    body=RedeemAuthorizationCodeSessionRequest(
                        code=code, code_verifier=code_verifier
                    ),
                )
            ),
            UserSessionResponse,
        )
        return Tokens(access_token=login.jwt, refresh_token=login.refresh_token)

    def refresh(self, *, refresh_token: str) -> Tokens | None:
        """Exchange a refresh token for a fresh pair.

        Args:
            refresh_token: The stored refresh token.

        Returns:
            The new pair, or ``None`` when the service rejected the token as
            expired, revoked, or already used. A rejection is an answer, not a
            failure. Anything else raises.

        Raises:
            ApiError: The service failed for a reason other than rejection.
        """
        resp = self._call(
            lambda: refresh_session.sync_detailed(
                client=self._client,
                body=RefreshSessionRequest(refresh_token=refresh_token),
            )
        )
        if not isinstance(resp.parsed, RefreshSessionResponse):
            return None
        return Tokens(
            access_token=resp.parsed.jwt, refresh_token=resp.parsed.refresh_token
        )

    def create_session_swap_code(self, *, refresh_token: str) -> str | None:
        """Mint a single-use code that signs the dltHub web app into this session.

        Args:
            refresh_token: The stored refresh token.

        Returns:
            The swap code, or ``None`` when the service rejected the token.

        Raises:
            ApiError: The service failed for a reason other than rejection.
        """
        resp = self._call(
            lambda: issue_swap_code_session.sync_detailed(
                client=self._client,
                body=IssueSwapCodeSessionRequest(refresh_token=refresh_token),
            )
        )
        if not isinstance(resp.parsed, IssueSwapCodeSessionResponse):
            return None
        return resp.parsed.swap_code

    def _record_client_update(self, response: httpx.Response) -> None:
        # The generated `UnexpectedStatus` drops headers, so read them from the wire.
        self._client_update = ClientUpdate.from_headers(response.headers)

    def _call(self, op: Callable[[], T]) -> T:
        """Run one generated operation, and map every failure to an SDK error.

        Args:
            op: Calls the generated operation.

        Returns:
            Its response.

        Raises:
            TransportTimeout: The request timed out.
            ConnectionFailed: The SDK did not reach the service.
            ApiError: The service answered a status that the operation does not
                declare.
        """
        try:
            return op()
        except UnexpectedStatus as e:
            raise _status_error(int(e.status_code), None, self._client_update) from e
        except httpx.TimeoutException as e:
            raise TransportTimeout(f"auth service timed out: {e}") from e
        except httpx.HTTPError as e:
            raise ConnectionFailed(
                f"the SDK did not reach the auth service: {e}"
            ) from e

    def _call_pollable(self, op: Callable[[], T]) -> T | Pending:
        """Run an operation whose "not finished yet" answer is a status, not a body.

        Args:
            op: Calls the generated operation.

        Returns:
            Its response, or :class:`~dlthub_sdk._auth.types.Pending`.

        Raises:
            ApiError: The service answered any other undeclared status.
        """
        try:
            return op()
        except UnexpectedStatus as e:
            if int(e.status_code) == _PENDING_STATUS:
                return Pending(slow_down=b"slow_down" in e.content)
            raise _status_error(int(e.status_code), None, self._client_update) from e
        except httpx.TimeoutException as e:
            raise TransportTimeout(f"auth service timed out: {e}") from e
        except httpx.HTTPError as e:
            raise ConnectionFailed(
                f"the SDK did not reach the auth service: {e}"
            ) from e

    def _unwrap(self, resp: Any, model: type[T]) -> T:
        """Return the success model of a generated response, or raise.

        Args:
            resp: The generated ``Response``.
            model: The success model this operation declares.

        Returns:
            The parsed success model.

        Raises:
            ApiError: The service answered with an error status.
            InvalidResponse: A success status whose body did not parse.
        """
        if isinstance(resp.parsed, model):
            return resp.parsed
        raise _status_error(int(resp.status_code), resp.parsed, self._client_update)


def _status_error(
    status: int, parsed: object, client_update: ClientUpdate | None
) -> ApiError | NotAuthenticated:
    """Map an auth-service status onto an SDK error.

    Args:
        status: The HTTP status.
        parsed: The parsed error model, when there was one.
        client_update: The upgrade hint the failing response advertised.

    Returns:
        The error to raise.
    """
    detail = getattr(parsed, "detail", None) or getattr(parsed, "message", None)
    text = str(detail) if detail else f"auth service returned {status}"
    if status == 401:
        return NotAuthenticated(text, status=status, client_update=client_update)
    if status == 400:
        return BadRequest(text, status=status, client_update=client_update)
    if status >= 500:
        return ServerError(text, status=status, client_update=client_update)
    if 200 <= status < 300:
        return InvalidResponse(
            f"auth service returned an unreadable {status} body",
            client_update=client_update,
        )
    return ApiError(text, status=status, client_update=client_update)
