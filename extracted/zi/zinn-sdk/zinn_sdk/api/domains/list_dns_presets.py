from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_preset_catalogue import DnsPresetCatalogue
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/dns/presets",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DnsPresetCatalogue | Error | None:
    if response.status_code == 200:
        response_200 = DnsPresetCatalogue.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DnsPresetCatalogue | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DnsPresetCatalogue | Error]:
    """List the built-in DNS presets.

     P4-063. Site builders (Squarespace, Shopify, GitHub Pages, Vercel, Netlify) and verification records
    (Google, Microsoft, Facebook, Apple, Bluesky), each with the parameters it needs and the records it
    writes, names relative to the zone. There is no MX preset (mail records belong to the mail settings)
    and no CAA preset.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsPresetCatalogue | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> DnsPresetCatalogue | Error | None:
    """List the built-in DNS presets.

     P4-063. Site builders (Squarespace, Shopify, GitHub Pages, Vercel, Netlify) and verification records
    (Google, Microsoft, Facebook, Apple, Bluesky), each with the parameters it needs and the records it
    writes, names relative to the zone. There is no MX preset (mail records belong to the mail settings)
    and no CAA preset.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsPresetCatalogue | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DnsPresetCatalogue | Error]:
    """List the built-in DNS presets.

     P4-063. Site builders (Squarespace, Shopify, GitHub Pages, Vercel, Netlify) and verification records
    (Google, Microsoft, Facebook, Apple, Bluesky), each with the parameters it needs and the records it
    writes, names relative to the zone. There is no MX preset (mail records belong to the mail settings)
    and no CAA preset.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsPresetCatalogue | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> DnsPresetCatalogue | Error | None:
    """List the built-in DNS presets.

     P4-063. Site builders (Squarespace, Shopify, GitHub Pages, Vercel, Netlify) and verification records
    (Google, Microsoft, Facebook, Apple, Bluesky), each with the parameters it needs and the records it
    writes, names relative to the zone. There is no MX preset (mail records belong to the mail settings)
    and no CAA preset.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsPresetCatalogue | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
