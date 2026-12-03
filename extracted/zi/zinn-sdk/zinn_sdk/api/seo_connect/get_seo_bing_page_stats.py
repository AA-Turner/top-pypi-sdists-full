import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_bing_page_stats import SeoBingPageStats
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    start: datetime.date | Unset = UNSET,
    end: datetime.date | Unset = UNSET,
    page: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_start: str | Unset = UNSET
    if not isinstance(start, Unset):
        json_start = start.isoformat()
    params["start"] = json_start

    json_end: str | Unset = UNSET
    if not isinstance(end, Unset):
        json_end = end.isoformat()
    params["end"] = json_end

    params["page"] = page

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/bing/page-stats",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoBingPageStats | None:
    if response.status_code == 200:
        response_200 = SeoBingPageStats.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoBingPageStats]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    start: datetime.date | Unset = UNSET,
    end: datetime.date | Unset = UNSET,
    page: str | Unset = UNSET,
) -> Response[Error | SeoBingPageStats]:
    """Bing clicks, impressions and positions per page per day for the linked site. Free.

     Bing Webmaster `GetPageStats` for the linked site, every row Bing holds (no cap), optionally
    narrowed to a date window and one page of this site. `409` `refusal.seoBing.notConnected` /
    `needsReconnect` when there is no usable key (a key Bing now refuses marks the link
    `needs_reconnect`). Needs `seo.read`.

    Args:
        start (datetime.date | Unset):
        end (datetime.date | Unset):
        page (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoBingPageStats]
    """

    kwargs = _get_kwargs(
        start=start,
        end=end,
        page=page,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    start: datetime.date | Unset = UNSET,
    end: datetime.date | Unset = UNSET,
    page: str | Unset = UNSET,
) -> Error | SeoBingPageStats | None:
    """Bing clicks, impressions and positions per page per day for the linked site. Free.

     Bing Webmaster `GetPageStats` for the linked site, every row Bing holds (no cap), optionally
    narrowed to a date window and one page of this site. `409` `refusal.seoBing.notConnected` /
    `needsReconnect` when there is no usable key (a key Bing now refuses marks the link
    `needs_reconnect`). Needs `seo.read`.

    Args:
        start (datetime.date | Unset):
        end (datetime.date | Unset):
        page (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoBingPageStats
    """

    return sync_detailed(
        client=client,
        start=start,
        end=end,
        page=page,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    start: datetime.date | Unset = UNSET,
    end: datetime.date | Unset = UNSET,
    page: str | Unset = UNSET,
) -> Response[Error | SeoBingPageStats]:
    """Bing clicks, impressions and positions per page per day for the linked site. Free.

     Bing Webmaster `GetPageStats` for the linked site, every row Bing holds (no cap), optionally
    narrowed to a date window and one page of this site. `409` `refusal.seoBing.notConnected` /
    `needsReconnect` when there is no usable key (a key Bing now refuses marks the link
    `needs_reconnect`). Needs `seo.read`.

    Args:
        start (datetime.date | Unset):
        end (datetime.date | Unset):
        page (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoBingPageStats]
    """

    kwargs = _get_kwargs(
        start=start,
        end=end,
        page=page,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    start: datetime.date | Unset = UNSET,
    end: datetime.date | Unset = UNSET,
    page: str | Unset = UNSET,
) -> Error | SeoBingPageStats | None:
    """Bing clicks, impressions and positions per page per day for the linked site. Free.

     Bing Webmaster `GetPageStats` for the linked site, every row Bing holds (no cap), optionally
    narrowed to a date window and one page of this site. `409` `refusal.seoBing.notConnected` /
    `needsReconnect` when there is no usable key (a key Bing now refuses marks the link
    `needs_reconnect`). Needs `seo.read`.

    Args:
        start (datetime.date | Unset):
        end (datetime.date | Unset):
        page (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoBingPageStats
    """

    return (
        await asyncio_detailed(
            client=client,
            start=start,
            end=end,
            page=page,
        )
    ).parsed
