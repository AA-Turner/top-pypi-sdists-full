from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.install_ads_word_press_zaraz_body import InstallAdsWordPressZarazBody
from ...models.install_ads_word_press_zaraz_response_200 import InstallAdsWordPressZarazResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: InstallAdsWordPressZarazBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ads-wordpress/zaraz/install",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | InstallAdsWordPressZarazResponse200 | None:
    if response.status_code == 200:
        response_200 = InstallAdsWordPressZarazResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | InstallAdsWordPressZarazResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: InstallAdsWordPressZarazBody | Unset = UNSET,
) -> Response[Error | InstallAdsWordPressZarazResponse200]:
    """One-click install of the tracking hub into the site's zone, from wp-admin.

     za-312. Site token only; audit action `ads.zaraz_install`. The dashboard's `installAdsZaraz` on the
    connection for this site's zone: only the `zinn_*` tools, triggers and our two consent purposes are
    written, Zaraz is switched on (`autoInjectScript`) and everything else of the customer's is kept;
    the zone is versioned first so the dashboard's 30-day undo reaches it. 404
    (`refusal.adsconnect.zaraz.noSuchConnection`) until the zone is connected. Refusals as
    `installAdsZaraz`.

    Args:
        body (InstallAdsWordPressZarazBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InstallAdsWordPressZarazResponse200]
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
    body: InstallAdsWordPressZarazBody | Unset = UNSET,
) -> Error | InstallAdsWordPressZarazResponse200 | None:
    """One-click install of the tracking hub into the site's zone, from wp-admin.

     za-312. Site token only; audit action `ads.zaraz_install`. The dashboard's `installAdsZaraz` on the
    connection for this site's zone: only the `zinn_*` tools, triggers and our two consent purposes are
    written, Zaraz is switched on (`autoInjectScript`) and everything else of the customer's is kept;
    the zone is versioned first so the dashboard's 30-day undo reaches it. 404
    (`refusal.adsconnect.zaraz.noSuchConnection`) until the zone is connected. Refusals as
    `installAdsZaraz`.

    Args:
        body (InstallAdsWordPressZarazBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InstallAdsWordPressZarazResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: InstallAdsWordPressZarazBody | Unset = UNSET,
) -> Response[Error | InstallAdsWordPressZarazResponse200]:
    """One-click install of the tracking hub into the site's zone, from wp-admin.

     za-312. Site token only; audit action `ads.zaraz_install`. The dashboard's `installAdsZaraz` on the
    connection for this site's zone: only the `zinn_*` tools, triggers and our two consent purposes are
    written, Zaraz is switched on (`autoInjectScript`) and everything else of the customer's is kept;
    the zone is versioned first so the dashboard's 30-day undo reaches it. 404
    (`refusal.adsconnect.zaraz.noSuchConnection`) until the zone is connected. Refusals as
    `installAdsZaraz`.

    Args:
        body (InstallAdsWordPressZarazBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InstallAdsWordPressZarazResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: InstallAdsWordPressZarazBody | Unset = UNSET,
) -> Error | InstallAdsWordPressZarazResponse200 | None:
    """One-click install of the tracking hub into the site's zone, from wp-admin.

     za-312. Site token only; audit action `ads.zaraz_install`. The dashboard's `installAdsZaraz` on the
    connection for this site's zone: only the `zinn_*` tools, triggers and our two consent purposes are
    written, Zaraz is switched on (`autoInjectScript`) and everything else of the customer's is kept;
    the zone is versioned first so the dashboard's 30-day undo reaches it. 404
    (`refusal.adsconnect.zaraz.noSuchConnection`) until the zone is connected. Refusals as
    `installAdsZaraz`.

    Args:
        body (InstallAdsWordPressZarazBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InstallAdsWordPressZarazResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
