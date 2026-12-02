from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.o_auth_protected_resource_metadata import OAuthProtectedResourceMetadata
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/.well-known/oauth-protected-resource/v1/mcp/ads",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> OAuthProtectedResourceMetadata | None:
    if response.status_code == 200:
        response_200 = OAuthProtectedResourceMetadata.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[OAuthProtectedResourceMetadata]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[OAuthProtectedResourceMetadata]:
    """The Zinn® Ads MCP endpoint's protected-resource metadata (RFC 9728 §3.1).

     The document a `401` from `/v1/mcp/ads` points at. Its `resource` is `…/v1/mcp/ads` and
    `scopes_supported` lists only the permissions a Zinn® Ads tool needs (docs/925 §1b).
    Unauthenticated.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OAuthProtectedResourceMetadata]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> OAuthProtectedResourceMetadata | None:
    """The Zinn® Ads MCP endpoint's protected-resource metadata (RFC 9728 §3.1).

     The document a `401` from `/v1/mcp/ads` points at. Its `resource` is `…/v1/mcp/ads` and
    `scopes_supported` lists only the permissions a Zinn® Ads tool needs (docs/925 §1b).
    Unauthenticated.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OAuthProtectedResourceMetadata
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[OAuthProtectedResourceMetadata]:
    """The Zinn® Ads MCP endpoint's protected-resource metadata (RFC 9728 §3.1).

     The document a `401` from `/v1/mcp/ads` points at. Its `resource` is `…/v1/mcp/ads` and
    `scopes_supported` lists only the permissions a Zinn® Ads tool needs (docs/925 §1b).
    Unauthenticated.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OAuthProtectedResourceMetadata]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> OAuthProtectedResourceMetadata | None:
    """The Zinn® Ads MCP endpoint's protected-resource metadata (RFC 9728 §3.1).

     The document a `401` from `/v1/mcp/ads` points at. Its `resource` is `…/v1/mcp/ads` and
    `scopes_supported` lists only the permissions a Zinn® Ads tool needs (docs/925 §1b).
    Unauthenticated.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OAuthProtectedResourceMetadata
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
