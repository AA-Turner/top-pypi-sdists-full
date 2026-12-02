from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.o_auth_authorization_server_metadata import OAuthAuthorizationServerMetadata
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/.well-known/openid-configuration",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OAuthAuthorizationServerMetadata | None:
    if response.status_code == 200:
        response_200 = OAuthAuthorizationServerMetadata.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OAuthAuthorizationServerMetadata]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OAuthAuthorizationServerMetadata]:
    """The authorization-server metadata at the OpenID discovery path.

     Identical to `/.well-known/oauth-authorization-server` (RFC 8414). Served because some AI-app
    clients (OpenAI's) try OpenID Connect discovery as well; no ID tokens are issued. `404` while the
    OAuth kill switch is off. Unauthenticated.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OAuthAuthorizationServerMetadata]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | OAuthAuthorizationServerMetadata | None:
    """The authorization-server metadata at the OpenID discovery path.

     Identical to `/.well-known/oauth-authorization-server` (RFC 8414). Served because some AI-app
    clients (OpenAI's) try OpenID Connect discovery as well; no ID tokens are issued. `404` while the
    OAuth kill switch is off. Unauthenticated.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OAuthAuthorizationServerMetadata
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OAuthAuthorizationServerMetadata]:
    """The authorization-server metadata at the OpenID discovery path.

     Identical to `/.well-known/oauth-authorization-server` (RFC 8414). Served because some AI-app
    clients (OpenAI's) try OpenID Connect discovery as well; no ID tokens are issued. `404` while the
    OAuth kill switch is off. Unauthenticated.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OAuthAuthorizationServerMetadata]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | OAuthAuthorizationServerMetadata | None:
    """The authorization-server metadata at the OpenID discovery path.

     Identical to `/.well-known/oauth-authorization-server` (RFC 8414). Served because some AI-app
    clients (OpenAI's) try OpenID Connect discovery as well; no ID tokens are issued. `404` while the
    OAuth kill switch is off. Unauthenticated.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OAuthAuthorizationServerMetadata
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
