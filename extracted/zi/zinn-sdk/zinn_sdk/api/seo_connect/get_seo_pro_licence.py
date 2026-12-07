from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_pro_licence import SeoProLicence
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/pro-licence",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoProLicence | None:
    if response.status_code == 200:
        response_200 = SeoProLicence.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoProLicence]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoProLicence]:
    """The site's Zinn® SEO Pro weekly rank-tracking allowance.

     P5-066. A verified, paid (never trial) Zinn® SEO Pro licence installed on THIS connected site gives
    a weekly allowance of rank-tracked phrases (Personal / Business / Agency), used before Zinn®
    credits; the week starts Monday 00:00 UTC. `weekly_allowance` is 0 until the plugin posts its
    licence and the engine verifies it with Freemius, and again 26 hours after the last verification.
    Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProLicence]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | SeoProLicence | None:
    """The site's Zinn® SEO Pro weekly rank-tracking allowance.

     P5-066. A verified, paid (never trial) Zinn® SEO Pro licence installed on THIS connected site gives
    a weekly allowance of rank-tracked phrases (Personal / Business / Agency), used before Zinn®
    credits; the week starts Monday 00:00 UTC. `weekly_allowance` is 0 until the plugin posts its
    licence and the engine verifies it with Freemius, and again 26 hours after the last verification.
    Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProLicence
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoProLicence]:
    """The site's Zinn® SEO Pro weekly rank-tracking allowance.

     P5-066. A verified, paid (never trial) Zinn® SEO Pro licence installed on THIS connected site gives
    a weekly allowance of rank-tracked phrases (Personal / Business / Agency), used before Zinn®
    credits; the week starts Monday 00:00 UTC. `weekly_allowance` is 0 until the plugin posts its
    licence and the engine verifies it with Freemius, and again 26 hours after the last verification.
    Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProLicence]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | SeoProLicence | None:
    """The site's Zinn® SEO Pro weekly rank-tracking allowance.

     P5-066. A verified, paid (never trial) Zinn® SEO Pro licence installed on THIS connected site gives
    a weekly allowance of rank-tracked phrases (Personal / Business / Agency), used before Zinn®
    credits; the week starts Monday 00:00 UTC. `weekly_allowance` is 0 until the plugin posts its
    licence and the engine verifies it with Freemius, and again 26 hours after the last verification.
    Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProLicence
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
