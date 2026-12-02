from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.o_auth_error_response import OAuthErrorResponse
from ...models.o_auth_token_request import OAuthTokenRequest
from ...models.o_auth_token_response import OAuthTokenResponse
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: OAuthTokenRequest | OAuthTokenRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/oauth/token",
    }

    if isinstance(body, OAuthTokenRequest):
        _kwargs["data"] = body.to_dict()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if isinstance(body, OAuthTokenRequest):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> OAuthErrorResponse | OAuthTokenResponse | None:
    if response.status_code == 200:
        response_200 = OAuthTokenResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = OAuthErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = OAuthErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 503:
        response_503 = OAuthErrorResponse.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[OAuthErrorResponse | OAuthTokenResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OAuthTokenRequest | OAuthTokenRequest | Unset = UNSET,
) -> Response[OAuthErrorResponse | OAuthTokenResponse]:
    """Exchange a code or refresh token for MCP access tokens (OAuth 2.1 token endpoint).

     `authorization_code` (with the PKCE `code_verifier`; a code is single-use and lives two minutes) or
    `refresh_token` (rotating: each refresh returns a new pair, and presenting a used refresh token
    again revokes the whole connection). Access tokens (`zoat_…`) last one hour and are accepted only on
    `/v1/mcp`. Confidential clients authenticate with HTTP Basic or `client_secret_post`.
    Unauthenticated otherwise.

    Args:
        body (OAuthTokenRequest):
        body (OAuthTokenRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OAuthErrorResponse | OAuthTokenResponse]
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
    client: AuthenticatedClient | Client,
    body: OAuthTokenRequest | OAuthTokenRequest | Unset = UNSET,
) -> OAuthErrorResponse | OAuthTokenResponse | None:
    """Exchange a code or refresh token for MCP access tokens (OAuth 2.1 token endpoint).

     `authorization_code` (with the PKCE `code_verifier`; a code is single-use and lives two minutes) or
    `refresh_token` (rotating: each refresh returns a new pair, and presenting a used refresh token
    again revokes the whole connection). Access tokens (`zoat_…`) last one hour and are accepted only on
    `/v1/mcp`. Confidential clients authenticate with HTTP Basic or `client_secret_post`.
    Unauthenticated otherwise.

    Args:
        body (OAuthTokenRequest):
        body (OAuthTokenRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OAuthErrorResponse | OAuthTokenResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OAuthTokenRequest | OAuthTokenRequest | Unset = UNSET,
) -> Response[OAuthErrorResponse | OAuthTokenResponse]:
    """Exchange a code or refresh token for MCP access tokens (OAuth 2.1 token endpoint).

     `authorization_code` (with the PKCE `code_verifier`; a code is single-use and lives two minutes) or
    `refresh_token` (rotating: each refresh returns a new pair, and presenting a used refresh token
    again revokes the whole connection). Access tokens (`zoat_…`) last one hour and are accepted only on
    `/v1/mcp`. Confidential clients authenticate with HTTP Basic or `client_secret_post`.
    Unauthenticated otherwise.

    Args:
        body (OAuthTokenRequest):
        body (OAuthTokenRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OAuthErrorResponse | OAuthTokenResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OAuthTokenRequest | OAuthTokenRequest | Unset = UNSET,
) -> OAuthErrorResponse | OAuthTokenResponse | None:
    """Exchange a code or refresh token for MCP access tokens (OAuth 2.1 token endpoint).

     `authorization_code` (with the PKCE `code_verifier`; a code is single-use and lives two minutes) or
    `refresh_token` (rotating: each refresh returns a new pair, and presenting a used refresh token
    again revokes the whole connection). Access tokens (`zoat_…`) last one hour and are accepted only on
    `/v1/mcp`. Confidential clients authenticate with HTTP Basic or `client_secret_post`.
    Unauthenticated otherwise.

    Args:
        body (OAuthTokenRequest):
        body (OAuthTokenRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OAuthErrorResponse | OAuthTokenResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
