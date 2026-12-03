from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_line_move_options import SiteLineMoveOptions
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    product_line: str | Unset = UNSET,
    region: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params["region"] = region

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/line-move".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteLineMoveOptions | None:
    if response.status_code == 200:
        response_200 = SiteLineMoveOptions.from_dict(response.json())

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
) -> Response[Error | SiteLineMoveOptions]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    region: str | Unset = UNSET,
) -> Response[Error | SiteLineMoveOptions]:
    """Whether this site can move to another hosting type now, and what it costs.

     P1-080. A site moves to another product line (today Footprint-Free to Mainstream) on a slot of that
    line: a free slot on a live subscription of the target line costs nothing; with none, `price_due` is
    true and `plan` names the cheapest monthly plan of the line, bought through the normal checkout.
    Nothing is charged here. `blocked_reason` says why a move cannot start now (`not_offered`,
    `not_on_fleet`, `move_in_progress`, `needs_plan`, `no_capacity`, `region_unavailable`); null means
    it can. `regions` lists the cities with a server of the target line that has room; `region` is the
    city the move lands in (the one asked for, else the site's own when it has room, else empty: the
    customer chooses, because a city is data residency). `move` is the move in flight and
    `move_back_until` the end of the seven-day window to take it back. The registrar delegation follows
    the new line at cutover; mailboxes are not touched. No server is named. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        region (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLineMoveOptions]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        product_line=product_line,
        region=region,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    region: str | Unset = UNSET,
) -> Error | SiteLineMoveOptions | None:
    """Whether this site can move to another hosting type now, and what it costs.

     P1-080. A site moves to another product line (today Footprint-Free to Mainstream) on a slot of that
    line: a free slot on a live subscription of the target line costs nothing; with none, `price_due` is
    true and `plan` names the cheapest monthly plan of the line, bought through the normal checkout.
    Nothing is charged here. `blocked_reason` says why a move cannot start now (`not_offered`,
    `not_on_fleet`, `move_in_progress`, `needs_plan`, `no_capacity`, `region_unavailable`); null means
    it can. `regions` lists the cities with a server of the target line that has room; `region` is the
    city the move lands in (the one asked for, else the site's own when it has room, else empty: the
    customer chooses, because a city is data residency). `move` is the move in flight and
    `move_back_until` the end of the seven-day window to take it back. The registrar delegation follows
    the new line at cutover; mailboxes are not touched. No server is named. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        region (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLineMoveOptions
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        product_line=product_line,
        region=region,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    region: str | Unset = UNSET,
) -> Response[Error | SiteLineMoveOptions]:
    """Whether this site can move to another hosting type now, and what it costs.

     P1-080. A site moves to another product line (today Footprint-Free to Mainstream) on a slot of that
    line: a free slot on a live subscription of the target line costs nothing; with none, `price_due` is
    true and `plan` names the cheapest monthly plan of the line, bought through the normal checkout.
    Nothing is charged here. `blocked_reason` says why a move cannot start now (`not_offered`,
    `not_on_fleet`, `move_in_progress`, `needs_plan`, `no_capacity`, `region_unavailable`); null means
    it can. `regions` lists the cities with a server of the target line that has room; `region` is the
    city the move lands in (the one asked for, else the site's own when it has room, else empty: the
    customer chooses, because a city is data residency). `move` is the move in flight and
    `move_back_until` the end of the seven-day window to take it back. The registrar delegation follows
    the new line at cutover; mailboxes are not touched. No server is named. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        region (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLineMoveOptions]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        product_line=product_line,
        region=region,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    region: str | Unset = UNSET,
) -> Error | SiteLineMoveOptions | None:
    """Whether this site can move to another hosting type now, and what it costs.

     P1-080. A site moves to another product line (today Footprint-Free to Mainstream) on a slot of that
    line: a free slot on a live subscription of the target line costs nothing; with none, `price_due` is
    true and `plan` names the cheapest monthly plan of the line, bought through the normal checkout.
    Nothing is charged here. `blocked_reason` says why a move cannot start now (`not_offered`,
    `not_on_fleet`, `move_in_progress`, `needs_plan`, `no_capacity`, `region_unavailable`); null means
    it can. `regions` lists the cities with a server of the target line that has room; `region` is the
    city the move lands in (the one asked for, else the site's own when it has room, else empty: the
    customer chooses, because a city is data residency). `move` is the move in flight and
    `move_back_until` the end of the seven-day window to take it back. The registrar delegation follows
    the new line at cutover; mailboxes are not touched. No server is named. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        region (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLineMoveOptions
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            product_line=product_line,
            region=region,
        )
    ).parsed
