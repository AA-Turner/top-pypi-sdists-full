from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_tracking_events_page import AdsTrackingEventsPage
from ...models.error import Error
from ...models.list_ads_tracking_events_network import ListAdsTrackingEventsNetwork
from ...models.list_ads_tracking_events_status import ListAdsTrackingEventsStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    network: ListAdsTrackingEventsNetwork | Unset = UNSET,
    status: ListAdsTrackingEventsStatus | Unset = UNSET,
    days: int | Unset = 30,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_network: str | Unset = UNSET
    if not isinstance(network, Unset):
        json_network = network.value

    params["network"] = json_network

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["days"] = days

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/tracking/events",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsTrackingEventsPage | Error | None:
    if response.status_code == 200:
        response_200 = AdsTrackingEventsPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsTrackingEventsPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    network: ListAdsTrackingEventsNetwork | Unset = UNSET,
    status: ListAdsTrackingEventsStatus | Unset = UNSET,
    days: int | Unset = 30,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[AdsTrackingEventsPage | Error]:
    """The event debugger — every real outcome and what each ad network did with it.

     Gated on `ads.view`; read-only (nothing is uploaded or retried). docs/1006 §21, za-130. Every real
    outcome (sale, trial, lead, sign-up, activation) the organisation's connected ad accounts received
    in the window, ONE row per event `(kind, external_ref)` — the same order sent to a Google and a
    Microsoft account is one row with two `networks` — newest first. Each network row says whether the
    network `accepted` it (uploaded), `rejected` it (with the network's `reason`), it is `waiting` to
    send, or it is `not_sendable` (no click id or hashed e-mail, outside the network's window, or a kind
    the network takes no upload for), plus the value corrections (refunds, a trial that became a sale)
    sent after it. `summary` counts the same window and filters per network. Keyset-paged over
    `(occurred_at, kind, external_ref)`: follow `page.next_cursor` until `page.has_more` is false (no
    limit on pages). A filter, window, page size or cursor this endpoint did not issue is a `422`
    (`refusal.adsconnect.badEventsQuery`), never a silent default.

    Args:
        org_id (UUID | Unset):
        network (ListAdsTrackingEventsNetwork | Unset):
        status (ListAdsTrackingEventsStatus | Unset):
        days (int | Unset):  Default: 30.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsTrackingEventsPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        network=network,
        status=status,
        days=days,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    network: ListAdsTrackingEventsNetwork | Unset = UNSET,
    status: ListAdsTrackingEventsStatus | Unset = UNSET,
    days: int | Unset = 30,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> AdsTrackingEventsPage | Error | None:
    """The event debugger — every real outcome and what each ad network did with it.

     Gated on `ads.view`; read-only (nothing is uploaded or retried). docs/1006 §21, za-130. Every real
    outcome (sale, trial, lead, sign-up, activation) the organisation's connected ad accounts received
    in the window, ONE row per event `(kind, external_ref)` — the same order sent to a Google and a
    Microsoft account is one row with two `networks` — newest first. Each network row says whether the
    network `accepted` it (uploaded), `rejected` it (with the network's `reason`), it is `waiting` to
    send, or it is `not_sendable` (no click id or hashed e-mail, outside the network's window, or a kind
    the network takes no upload for), plus the value corrections (refunds, a trial that became a sale)
    sent after it. `summary` counts the same window and filters per network. Keyset-paged over
    `(occurred_at, kind, external_ref)`: follow `page.next_cursor` until `page.has_more` is false (no
    limit on pages). A filter, window, page size or cursor this endpoint did not issue is a `422`
    (`refusal.adsconnect.badEventsQuery`), never a silent default.

    Args:
        org_id (UUID | Unset):
        network (ListAdsTrackingEventsNetwork | Unset):
        status (ListAdsTrackingEventsStatus | Unset):
        days (int | Unset):  Default: 30.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsTrackingEventsPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        network=network,
        status=status,
        days=days,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    network: ListAdsTrackingEventsNetwork | Unset = UNSET,
    status: ListAdsTrackingEventsStatus | Unset = UNSET,
    days: int | Unset = 30,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[AdsTrackingEventsPage | Error]:
    """The event debugger — every real outcome and what each ad network did with it.

     Gated on `ads.view`; read-only (nothing is uploaded or retried). docs/1006 §21, za-130. Every real
    outcome (sale, trial, lead, sign-up, activation) the organisation's connected ad accounts received
    in the window, ONE row per event `(kind, external_ref)` — the same order sent to a Google and a
    Microsoft account is one row with two `networks` — newest first. Each network row says whether the
    network `accepted` it (uploaded), `rejected` it (with the network's `reason`), it is `waiting` to
    send, or it is `not_sendable` (no click id or hashed e-mail, outside the network's window, or a kind
    the network takes no upload for), plus the value corrections (refunds, a trial that became a sale)
    sent after it. `summary` counts the same window and filters per network. Keyset-paged over
    `(occurred_at, kind, external_ref)`: follow `page.next_cursor` until `page.has_more` is false (no
    limit on pages). A filter, window, page size or cursor this endpoint did not issue is a `422`
    (`refusal.adsconnect.badEventsQuery`), never a silent default.

    Args:
        org_id (UUID | Unset):
        network (ListAdsTrackingEventsNetwork | Unset):
        status (ListAdsTrackingEventsStatus | Unset):
        days (int | Unset):  Default: 30.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsTrackingEventsPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        network=network,
        status=status,
        days=days,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    network: ListAdsTrackingEventsNetwork | Unset = UNSET,
    status: ListAdsTrackingEventsStatus | Unset = UNSET,
    days: int | Unset = 30,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> AdsTrackingEventsPage | Error | None:
    """The event debugger — every real outcome and what each ad network did with it.

     Gated on `ads.view`; read-only (nothing is uploaded or retried). docs/1006 §21, za-130. Every real
    outcome (sale, trial, lead, sign-up, activation) the organisation's connected ad accounts received
    in the window, ONE row per event `(kind, external_ref)` — the same order sent to a Google and a
    Microsoft account is one row with two `networks` — newest first. Each network row says whether the
    network `accepted` it (uploaded), `rejected` it (with the network's `reason`), it is `waiting` to
    send, or it is `not_sendable` (no click id or hashed e-mail, outside the network's window, or a kind
    the network takes no upload for), plus the value corrections (refunds, a trial that became a sale)
    sent after it. `summary` counts the same window and filters per network. Keyset-paged over
    `(occurred_at, kind, external_ref)`: follow `page.next_cursor` until `page.has_more` is false (no
    limit on pages). A filter, window, page size or cursor this endpoint did not issue is a `422`
    (`refusal.adsconnect.badEventsQuery`), never a silent default.

    Args:
        org_id (UUID | Unset):
        network (ListAdsTrackingEventsNetwork | Unset):
        status (ListAdsTrackingEventsStatus | Unset):
        days (int | Unset):  Default: 30.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsTrackingEventsPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            network=network,
            status=status,
            days=days,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
