from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.body_too_large import BodyTooLarge
from ...models.invalid_request import InvalidRequest
from ...models.invalid_target import InvalidTarget
from ...models.server_error import ServerError
from ...models.temporarily_unavailable import TemporarilyUnavailable
from ...models.token_exchange_form import TokenExchangeForm
from ...models.token_refused import TokenRefused
from ...models.token_response import TokenResponse
from ...models.use_dpop_nonce import UseDpopNonce
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: TokenExchangeForm,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/oauth/token",
    }

    _kwargs["data"] = body.to_dict()
    headers["Content-Type"] = "application/x-www-form-urlencoded"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    BodyTooLarge
    | InvalidRequest
    | InvalidTarget
    | TokenRefused
    | UseDpopNonce
    | ServerError
    | TemporarilyUnavailable
    | TokenResponse
    | None
):
    if response.status_code == 200:
        response_200 = TokenResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:

        def _parse_response_400(
            data: object,
        ) -> InvalidRequest | InvalidTarget | TokenRefused | UseDpopNonce:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_400_type_0 = InvalidRequest.from_dict(data)

                return response_400_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_400_type_1 = TokenRefused.from_dict(data)

                return response_400_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_400_type_2 = UseDpopNonce.from_dict(data)

                return response_400_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_400_type_3 = InvalidTarget.from_dict(data)

            return response_400_type_3

        response_400 = _parse_response_400(response.json())

        return response_400

    if response.status_code == 413:
        response_413 = BodyTooLarge.from_dict(response.json())

        return response_413

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if response.status_code == 503:
        response_503 = TemporarilyUnavailable.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    BodyTooLarge
    | InvalidRequest
    | InvalidTarget
    | TokenRefused
    | UseDpopNonce
    | ServerError
    | TemporarilyUnavailable
    | TokenResponse
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: TokenExchangeForm,
) -> Response[
    BodyTooLarge
    | InvalidRequest
    | InvalidTarget
    | TokenRefused
    | UseDpopNonce
    | ServerError
    | TemporarilyUnavailable
    | TokenResponse
]:
    """Exchanges a Clerk credential for a session (RFC 8693), bound to the key of
    the request's DPoP proof (`DPoP` header, RFC 9449, with the server's nonce
    and a signed body: added by the SDKs below the generated client). A
    person's membership and permissions are read from Clerk at every exchange, and the
    workspace must be served in this STS's region. A grant's actor exchanges
    the grant, with its own session as `actor_token`, for a 5-minute session of
    the grant's subject, for one service of its audience (spec §6.3). A
    service exchanges a third-party OAuth token issued for it, or an API key
    sent to it, with its own session as `actor_token`: the session acts
    through it (`act`).

    Args:
        body (TokenExchangeForm): A token exchange request (RFC 8693 §2.1): any other parameter is
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BodyTooLarge | InvalidRequest | InvalidTarget | TokenRefused | UseDpopNonce | ServerError | TemporarilyUnavailable | TokenResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: TokenExchangeForm,
) -> (
    BodyTooLarge
    | InvalidRequest
    | InvalidTarget
    | TokenRefused
    | UseDpopNonce
    | ServerError
    | TemporarilyUnavailable
    | TokenResponse
    | None
):
    """Exchanges a Clerk credential for a session (RFC 8693), bound to the key of
    the request's DPoP proof (`DPoP` header, RFC 9449, with the server's nonce
    and a signed body: added by the SDKs below the generated client). A
    person's membership and permissions are read from Clerk at every exchange, and the
    workspace must be served in this STS's region. A grant's actor exchanges
    the grant, with its own session as `actor_token`, for a 5-minute session of
    the grant's subject, for one service of its audience (spec §6.3). A
    service exchanges a third-party OAuth token issued for it, or an API key
    sent to it, with its own session as `actor_token`: the session acts
    through it (`act`).

    Args:
        body (TokenExchangeForm): A token exchange request (RFC 8693 §2.1): any other parameter is
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BodyTooLarge | InvalidRequest | InvalidTarget | TokenRefused | UseDpopNonce | ServerError | TemporarilyUnavailable | TokenResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: TokenExchangeForm,
) -> Response[
    BodyTooLarge
    | InvalidRequest
    | InvalidTarget
    | TokenRefused
    | UseDpopNonce
    | ServerError
    | TemporarilyUnavailable
    | TokenResponse
]:
    """Exchanges a Clerk credential for a session (RFC 8693), bound to the key of
    the request's DPoP proof (`DPoP` header, RFC 9449, with the server's nonce
    and a signed body: added by the SDKs below the generated client). A
    person's membership and permissions are read from Clerk at every exchange, and the
    workspace must be served in this STS's region. A grant's actor exchanges
    the grant, with its own session as `actor_token`, for a 5-minute session of
    the grant's subject, for one service of its audience (spec §6.3). A
    service exchanges a third-party OAuth token issued for it, or an API key
    sent to it, with its own session as `actor_token`: the session acts
    through it (`act`).

    Args:
        body (TokenExchangeForm): A token exchange request (RFC 8693 §2.1): any other parameter is
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BodyTooLarge | InvalidRequest | InvalidTarget | TokenRefused | UseDpopNonce | ServerError | TemporarilyUnavailable | TokenResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: TokenExchangeForm,
) -> (
    BodyTooLarge
    | InvalidRequest
    | InvalidTarget
    | TokenRefused
    | UseDpopNonce
    | ServerError
    | TemporarilyUnavailable
    | TokenResponse
    | None
):
    """Exchanges a Clerk credential for a session (RFC 8693), bound to the key of
    the request's DPoP proof (`DPoP` header, RFC 9449, with the server's nonce
    and a signed body: added by the SDKs below the generated client). A
    person's membership and permissions are read from Clerk at every exchange, and the
    workspace must be served in this STS's region. A grant's actor exchanges
    the grant, with its own session as `actor_token`, for a 5-minute session of
    the grant's subject, for one service of its audience (spec §6.3). A
    service exchanges a third-party OAuth token issued for it, or an API key
    sent to it, with its own session as `actor_token`: the session acts
    through it (`act`).

    Args:
        body (TokenExchangeForm): A token exchange request (RFC 8693 §2.1): any other parameter is
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BodyTooLarge | InvalidRequest | InvalidTarget | TokenRefused | UseDpopNonce | ServerError | TemporarilyUnavailable | TokenResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
