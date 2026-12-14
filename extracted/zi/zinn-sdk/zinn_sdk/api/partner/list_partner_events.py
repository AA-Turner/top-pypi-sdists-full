from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_event_page import PartnerEventPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    after: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["after"] = after

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/events",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerEventPage | None:
    if response.status_code == 200:
        response_200 = PartnerEventPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PartnerEventPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    after: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | PartnerEventPage]:
    """Poll what happened to your customers' orders and domains.

     Oldest first by the time each event was written, strictly after `after` (the `next_cursor` of your
    previous page; omit it to start from the beginning). Event ids are NOT time-ordered, so never
    compare them yourself: the cursor is the only position. An `after` that is not an event this feed
    served you is a `422`. Only customers whose link is `active` are included; order events cover only
    orders you placed; domain events cover every domain in a linked organization. Events are released 30
    seconds after they are written so a slow transaction cannot land behind your cursor — delivery is at
    least once, so de-duplicate on `id`. A type added to this feed is served only from the moment it
    joined: older events of that type are never returned (`domain.transferred_in`,
    `domain.transfer_failed`, `partner.domain_transfer_failed` from 2026-11-18T16:00Z;
    `domain.transfer_awaiting_approval` from 2026-11-18T18:00Z). A page can be shorter than `limit` and
    still have `has_more: true`. Webhooks ARE offered — see `/v1/partner/webhooks` — and this feed
    remains the authoritative catch-up behind them. Requires `partner.domains` or
    `partner.seo_autopilot`, and each scope reads only its own event types: `partner.domains` reads the
    `order.*`, `domain.*` and `partner.*` events, `partner.seo_autopilot` reads the `seo_order.*` events
    (served from 2026-12-14T00:00Z); a key holding both reads both.

    Args:
        after (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerEventPage]
    """

    kwargs = _get_kwargs(
        after=after,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    after: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | PartnerEventPage | None:
    """Poll what happened to your customers' orders and domains.

     Oldest first by the time each event was written, strictly after `after` (the `next_cursor` of your
    previous page; omit it to start from the beginning). Event ids are NOT time-ordered, so never
    compare them yourself: the cursor is the only position. An `after` that is not an event this feed
    served you is a `422`. Only customers whose link is `active` are included; order events cover only
    orders you placed; domain events cover every domain in a linked organization. Events are released 30
    seconds after they are written so a slow transaction cannot land behind your cursor — delivery is at
    least once, so de-duplicate on `id`. A type added to this feed is served only from the moment it
    joined: older events of that type are never returned (`domain.transferred_in`,
    `domain.transfer_failed`, `partner.domain_transfer_failed` from 2026-11-18T16:00Z;
    `domain.transfer_awaiting_approval` from 2026-11-18T18:00Z). A page can be shorter than `limit` and
    still have `has_more: true`. Webhooks ARE offered — see `/v1/partner/webhooks` — and this feed
    remains the authoritative catch-up behind them. Requires `partner.domains` or
    `partner.seo_autopilot`, and each scope reads only its own event types: `partner.domains` reads the
    `order.*`, `domain.*` and `partner.*` events, `partner.seo_autopilot` reads the `seo_order.*` events
    (served from 2026-12-14T00:00Z); a key holding both reads both.

    Args:
        after (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerEventPage
    """

    return sync_detailed(
        client=client,
        after=after,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    after: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | PartnerEventPage]:
    """Poll what happened to your customers' orders and domains.

     Oldest first by the time each event was written, strictly after `after` (the `next_cursor` of your
    previous page; omit it to start from the beginning). Event ids are NOT time-ordered, so never
    compare them yourself: the cursor is the only position. An `after` that is not an event this feed
    served you is a `422`. Only customers whose link is `active` are included; order events cover only
    orders you placed; domain events cover every domain in a linked organization. Events are released 30
    seconds after they are written so a slow transaction cannot land behind your cursor — delivery is at
    least once, so de-duplicate on `id`. A type added to this feed is served only from the moment it
    joined: older events of that type are never returned (`domain.transferred_in`,
    `domain.transfer_failed`, `partner.domain_transfer_failed` from 2026-11-18T16:00Z;
    `domain.transfer_awaiting_approval` from 2026-11-18T18:00Z). A page can be shorter than `limit` and
    still have `has_more: true`. Webhooks ARE offered — see `/v1/partner/webhooks` — and this feed
    remains the authoritative catch-up behind them. Requires `partner.domains` or
    `partner.seo_autopilot`, and each scope reads only its own event types: `partner.domains` reads the
    `order.*`, `domain.*` and `partner.*` events, `partner.seo_autopilot` reads the `seo_order.*` events
    (served from 2026-12-14T00:00Z); a key holding both reads both.

    Args:
        after (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerEventPage]
    """

    kwargs = _get_kwargs(
        after=after,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    after: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | PartnerEventPage | None:
    """Poll what happened to your customers' orders and domains.

     Oldest first by the time each event was written, strictly after `after` (the `next_cursor` of your
    previous page; omit it to start from the beginning). Event ids are NOT time-ordered, so never
    compare them yourself: the cursor is the only position. An `after` that is not an event this feed
    served you is a `422`. Only customers whose link is `active` are included; order events cover only
    orders you placed; domain events cover every domain in a linked organization. Events are released 30
    seconds after they are written so a slow transaction cannot land behind your cursor — delivery is at
    least once, so de-duplicate on `id`. A type added to this feed is served only from the moment it
    joined: older events of that type are never returned (`domain.transferred_in`,
    `domain.transfer_failed`, `partner.domain_transfer_failed` from 2026-11-18T16:00Z;
    `domain.transfer_awaiting_approval` from 2026-11-18T18:00Z). A page can be shorter than `limit` and
    still have `has_more: true`. Webhooks ARE offered — see `/v1/partner/webhooks` — and this feed
    remains the authoritative catch-up behind them. Requires `partner.domains` or
    `partner.seo_autopilot`, and each scope reads only its own event types: `partner.domains` reads the
    `order.*`, `domain.*` and `partner.*` events, `partner.seo_autopilot` reads the `seo_order.*` events
    (served from 2026-12-14T00:00Z); a key holding both reads both.

    Args:
        after (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerEventPage
    """

    return (
        await asyncio_detailed(
            client=client,
            after=after,
            limit=limit,
        )
    ).parsed
