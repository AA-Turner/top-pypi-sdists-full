from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_word_press_config import AdsWordPressConfig
from ...models.ads_word_press_heartbeat_body import AdsWordPressHeartbeatBody
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AdsWordPressHeartbeatBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ads-wordpress/heartbeat",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsWordPressConfig | Error | None:
    if response.status_code == 200:
        response_200 = AdsWordPressConfig.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsWordPressConfig | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: AdsWordPressHeartbeatBody | Unset = UNSET,
) -> Response[AdsWordPressConfig | Error]:
    """The plugin reports in and reads its config.

     Site token only. Records the plugin and WordPress versions, whether Cloudflare fronts the site, the
    tag mode and, per UTC day, how many purchases the plugin sent through Zaraz (`zaraz_sent`, running
    totals; days in the future or older than 35 days are dropped). WPPAID: also each path's own per-day
    counts, so the dashboard measures the browser path and the server upload apart — `zaraz_delivered`
    (handed to Zaraz in the visitor's browser), `zaraz_declined` (withheld: no ad consent) and
    `orders_reported` (paid orders queued for the server upload). A counter not sent keeps what it had.
    The site calls us; nothing calls the site (§2.56).

    Args:
        body (AdsWordPressHeartbeatBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsWordPressConfig | Error]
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
    body: AdsWordPressHeartbeatBody | Unset = UNSET,
) -> AdsWordPressConfig | Error | None:
    """The plugin reports in and reads its config.

     Site token only. Records the plugin and WordPress versions, whether Cloudflare fronts the site, the
    tag mode and, per UTC day, how many purchases the plugin sent through Zaraz (`zaraz_sent`, running
    totals; days in the future or older than 35 days are dropped). WPPAID: also each path's own per-day
    counts, so the dashboard measures the browser path and the server upload apart — `zaraz_delivered`
    (handed to Zaraz in the visitor's browser), `zaraz_declined` (withheld: no ad consent) and
    `orders_reported` (paid orders queued for the server upload). A counter not sent keeps what it had.
    The site calls us; nothing calls the site (§2.56).

    Args:
        body (AdsWordPressHeartbeatBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsWordPressConfig | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: AdsWordPressHeartbeatBody | Unset = UNSET,
) -> Response[AdsWordPressConfig | Error]:
    """The plugin reports in and reads its config.

     Site token only. Records the plugin and WordPress versions, whether Cloudflare fronts the site, the
    tag mode and, per UTC day, how many purchases the plugin sent through Zaraz (`zaraz_sent`, running
    totals; days in the future or older than 35 days are dropped). WPPAID: also each path's own per-day
    counts, so the dashboard measures the browser path and the server upload apart — `zaraz_delivered`
    (handed to Zaraz in the visitor's browser), `zaraz_declined` (withheld: no ad consent) and
    `orders_reported` (paid orders queued for the server upload). A counter not sent keeps what it had.
    The site calls us; nothing calls the site (§2.56).

    Args:
        body (AdsWordPressHeartbeatBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsWordPressConfig | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: AdsWordPressHeartbeatBody | Unset = UNSET,
) -> AdsWordPressConfig | Error | None:
    """The plugin reports in and reads its config.

     Site token only. Records the plugin and WordPress versions, whether Cloudflare fronts the site, the
    tag mode and, per UTC day, how many purchases the plugin sent through Zaraz (`zaraz_sent`, running
    totals; days in the future or older than 35 days are dropped). WPPAID: also each path's own per-day
    counts, so the dashboard measures the browser path and the server upload apart — `zaraz_delivered`
    (handed to Zaraz in the visitor's browser), `zaraz_declined` (withheld: no ad consent) and
    `orders_reported` (paid orders queued for the server upload). A counter not sent keeps what it had.
    The site calls us; nothing calls the site (§2.56).

    Args:
        body (AdsWordPressHeartbeatBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsWordPressConfig | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
