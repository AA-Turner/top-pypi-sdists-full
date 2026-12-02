from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_ads_word_press_zaraz_body import ConnectAdsWordPressZarazBody
from ...models.connect_ads_word_press_zaraz_response_201 import ConnectAdsWordPressZarazResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ConnectAdsWordPressZarazBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ads-wordpress/zaraz/connect",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectAdsWordPressZarazResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = ConnectAdsWordPressZarazResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectAdsWordPressZarazResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: ConnectAdsWordPressZarazBody,
) -> Response[ConnectAdsWordPressZarazResponse201 | Error]:
    """Connect the Cloudflare zone serving this site for Zaraz, from wp-admin.

     za-312. Site token only; audit action `ads.zaraz_connect`. Among the zones the pasted token reaches,
    the one serving the site's host is connected exactly as the dashboard's `createAdsZarazConnection`
    does (READ and EDIT proved, nothing written). The token goes to Vault and is never stored on the
    site, in the database or returned. Refusals (422, `refusal.adsconnect.zaraz.<code>`): `tokenShape`,
    `tokenRejected`, `permissionMissing`, `zoneNotFound` (no reached zone serves this site),
    `zoneNotActive` (the zone's nameservers are not switched yet), `rateLimited`, `unavailable`,
    `unexpected`, `vaultUnavailable`.

    Args:
        body (ConnectAdsWordPressZarazBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectAdsWordPressZarazResponse201 | Error]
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
    body: ConnectAdsWordPressZarazBody,
) -> ConnectAdsWordPressZarazResponse201 | Error | None:
    """Connect the Cloudflare zone serving this site for Zaraz, from wp-admin.

     za-312. Site token only; audit action `ads.zaraz_connect`. Among the zones the pasted token reaches,
    the one serving the site's host is connected exactly as the dashboard's `createAdsZarazConnection`
    does (READ and EDIT proved, nothing written). The token goes to Vault and is never stored on the
    site, in the database or returned. Refusals (422, `refusal.adsconnect.zaraz.<code>`): `tokenShape`,
    `tokenRejected`, `permissionMissing`, `zoneNotFound` (no reached zone serves this site),
    `zoneNotActive` (the zone's nameservers are not switched yet), `rateLimited`, `unavailable`,
    `unexpected`, `vaultUnavailable`.

    Args:
        body (ConnectAdsWordPressZarazBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectAdsWordPressZarazResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: ConnectAdsWordPressZarazBody,
) -> Response[ConnectAdsWordPressZarazResponse201 | Error]:
    """Connect the Cloudflare zone serving this site for Zaraz, from wp-admin.

     za-312. Site token only; audit action `ads.zaraz_connect`. Among the zones the pasted token reaches,
    the one serving the site's host is connected exactly as the dashboard's `createAdsZarazConnection`
    does (READ and EDIT proved, nothing written). The token goes to Vault and is never stored on the
    site, in the database or returned. Refusals (422, `refusal.adsconnect.zaraz.<code>`): `tokenShape`,
    `tokenRejected`, `permissionMissing`, `zoneNotFound` (no reached zone serves this site),
    `zoneNotActive` (the zone's nameservers are not switched yet), `rateLimited`, `unavailable`,
    `unexpected`, `vaultUnavailable`.

    Args:
        body (ConnectAdsWordPressZarazBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectAdsWordPressZarazResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: ConnectAdsWordPressZarazBody,
) -> ConnectAdsWordPressZarazResponse201 | Error | None:
    """Connect the Cloudflare zone serving this site for Zaraz, from wp-admin.

     za-312. Site token only; audit action `ads.zaraz_connect`. Among the zones the pasted token reaches,
    the one serving the site's host is connected exactly as the dashboard's `createAdsZarazConnection`
    does (READ and EDIT proved, nothing written). The token goes to Vault and is never stored on the
    site, in the database or returned. Refusals (422, `refusal.adsconnect.zaraz.<code>`): `tokenShape`,
    `tokenRejected`, `permissionMissing`, `zoneNotFound` (no reached zone serves this site),
    `zoneNotActive` (the zone's nameservers are not switched yet), `rateLimited`, `unavailable`,
    `unexpected`, `vaultUnavailable`.

    Args:
        body (ConnectAdsWordPressZarazBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectAdsWordPressZarazResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
