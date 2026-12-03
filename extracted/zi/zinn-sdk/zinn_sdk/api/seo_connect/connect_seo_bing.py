from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_bing_key import SeoBingKey
from ...models.seo_bing_link import SeoBingLink
from ...types import Response


def _get_kwargs(
    *,
    body: SeoBingKey,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-connection/bing",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoBingLink | None:
    if response.status_code == 200:
        response_200 = SeoBingLink.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SeoBingLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoBingKey,
) -> Response[Error | SeoBingLink]:
    """Connect the site's Bing Webmaster account with its own API key.

     Proves the key against Bing (`GetUserSites`) and links the verified Bing site that is this site's
    address. The key is kept in Vault only (`secret/orgs/<org>/seo-connections/<id>`), never in a
    column, a log or a response. Refusals: `refusal.seoBing.badKey`, `keyRejected`, `siteNotInAccount`,
    `siteNotVerified` (422), `vendorBusy`, `vendorUnavailable`, `vaultUnavailable` (503). Audited
    (`seo_bing.connected`). Needs `seo.run`.

    Args:
        body (SeoBingKey):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoBingLink]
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
    body: SeoBingKey,
) -> Error | SeoBingLink | None:
    """Connect the site's Bing Webmaster account with its own API key.

     Proves the key against Bing (`GetUserSites`) and links the verified Bing site that is this site's
    address. The key is kept in Vault only (`secret/orgs/<org>/seo-connections/<id>`), never in a
    column, a log or a response. Refusals: `refusal.seoBing.badKey`, `keyRejected`, `siteNotInAccount`,
    `siteNotVerified` (422), `vendorBusy`, `vendorUnavailable`, `vaultUnavailable` (503). Audited
    (`seo_bing.connected`). Needs `seo.run`.

    Args:
        body (SeoBingKey):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoBingLink
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoBingKey,
) -> Response[Error | SeoBingLink]:
    """Connect the site's Bing Webmaster account with its own API key.

     Proves the key against Bing (`GetUserSites`) and links the verified Bing site that is this site's
    address. The key is kept in Vault only (`secret/orgs/<org>/seo-connections/<id>`), never in a
    column, a log or a response. Refusals: `refusal.seoBing.badKey`, `keyRejected`, `siteNotInAccount`,
    `siteNotVerified` (422), `vendorBusy`, `vendorUnavailable`, `vaultUnavailable` (503). Audited
    (`seo_bing.connected`). Needs `seo.run`.

    Args:
        body (SeoBingKey):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoBingLink]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoBingKey,
) -> Error | SeoBingLink | None:
    """Connect the site's Bing Webmaster account with its own API key.

     Proves the key against Bing (`GetUserSites`) and links the verified Bing site that is this site's
    address. The key is kept in Vault only (`secret/orgs/<org>/seo-connections/<id>`), never in a
    column, a log or a response. Refusals: `refusal.seoBing.badKey`, `keyRejected`, `siteNotInAccount`,
    `siteNotVerified` (422), `vendorBusy`, `vendorUnavailable`, `vaultUnavailable` (503). Audited
    (`seo_bing.connected`). Needs `seo.run`.

    Args:
        body (SeoBingKey):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoBingLink
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
