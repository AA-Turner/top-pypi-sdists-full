from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_server_events_received import AdsServerEventsReceived
from ...models.error import Error
from ...models.send_ads_server_events_body import SendAdsServerEventsBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SendAdsServerEventsBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/events",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsServerEventsReceived | Error | None:
    if response.status_code == 200:
        response_200 = AdsServerEventsReceived.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = AdsServerEventsReceived.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[AdsServerEventsReceived | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SendAdsServerEventsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsServerEventsReceived | Error]:
    """The server events API — send a conversion once; it goes to every connected network.

     Gated on `ads.manage`; audit action `ads.server_events_received`.
    docs/1006.d/features/za-129-server-events.md, za-129. Your server sends each conversion ONCE with
    your own `event_id`; it is stored once per organisation (a retry or a double send is a duplicate,
    listed in `duplicate_event_ids`) and then fanned out, in the background, to every connected ad
    account of the organisation (Google Ads offline / enhanced conversions, Microsoft offline
    conversions, the Meta Conversions API, the X Conversion API). `event_id` is the transaction / event
    id every network receives, so no network counts one conversion twice — send the same id from your
    browser pixel to dedupe the pair. A plain `email` is SHA-256-hashed at the door and dropped; never
    send other personal data. `consent` is kept as sent: Google receives it, and Meta and X are never
    sent an event whose consent is `DENIED`. Money is integer minor units plus an ISO 4217 currency. Up
    to 500 events per request (no limit on requests). Uploads follow each account's tracking settings
    (an upload action per kind, recovery on) and stop while an account is paused or its kill switch is
    on, or the subscription is not in good standing — they resume by themselves. `202` when any event
    was new; `200` when all were duplicates. A long-lived API key (`zdk_…`) holding `ads.manage` in the
    organisation authenticates here.

    Args:
        org_id (UUID | Unset):
        body (SendAdsServerEventsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsServerEventsReceived | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SendAdsServerEventsBody,
    org_id: UUID | Unset = UNSET,
) -> AdsServerEventsReceived | Error | None:
    """The server events API — send a conversion once; it goes to every connected network.

     Gated on `ads.manage`; audit action `ads.server_events_received`.
    docs/1006.d/features/za-129-server-events.md, za-129. Your server sends each conversion ONCE with
    your own `event_id`; it is stored once per organisation (a retry or a double send is a duplicate,
    listed in `duplicate_event_ids`) and then fanned out, in the background, to every connected ad
    account of the organisation (Google Ads offline / enhanced conversions, Microsoft offline
    conversions, the Meta Conversions API, the X Conversion API). `event_id` is the transaction / event
    id every network receives, so no network counts one conversion twice — send the same id from your
    browser pixel to dedupe the pair. A plain `email` is SHA-256-hashed at the door and dropped; never
    send other personal data. `consent` is kept as sent: Google receives it, and Meta and X are never
    sent an event whose consent is `DENIED`. Money is integer minor units plus an ISO 4217 currency. Up
    to 500 events per request (no limit on requests). Uploads follow each account's tracking settings
    (an upload action per kind, recovery on) and stop while an account is paused or its kill switch is
    on, or the subscription is not in good standing — they resume by themselves. `202` when any event
    was new; `200` when all were duplicates. A long-lived API key (`zdk_…`) holding `ads.manage` in the
    organisation authenticates here.

    Args:
        org_id (UUID | Unset):
        body (SendAdsServerEventsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsServerEventsReceived | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SendAdsServerEventsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsServerEventsReceived | Error]:
    """The server events API — send a conversion once; it goes to every connected network.

     Gated on `ads.manage`; audit action `ads.server_events_received`.
    docs/1006.d/features/za-129-server-events.md, za-129. Your server sends each conversion ONCE with
    your own `event_id`; it is stored once per organisation (a retry or a double send is a duplicate,
    listed in `duplicate_event_ids`) and then fanned out, in the background, to every connected ad
    account of the organisation (Google Ads offline / enhanced conversions, Microsoft offline
    conversions, the Meta Conversions API, the X Conversion API). `event_id` is the transaction / event
    id every network receives, so no network counts one conversion twice — send the same id from your
    browser pixel to dedupe the pair. A plain `email` is SHA-256-hashed at the door and dropped; never
    send other personal data. `consent` is kept as sent: Google receives it, and Meta and X are never
    sent an event whose consent is `DENIED`. Money is integer minor units plus an ISO 4217 currency. Up
    to 500 events per request (no limit on requests). Uploads follow each account's tracking settings
    (an upload action per kind, recovery on) and stop while an account is paused or its kill switch is
    on, or the subscription is not in good standing — they resume by themselves. `202` when any event
    was new; `200` when all were duplicates. A long-lived API key (`zdk_…`) holding `ads.manage` in the
    organisation authenticates here.

    Args:
        org_id (UUID | Unset):
        body (SendAdsServerEventsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsServerEventsReceived | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SendAdsServerEventsBody,
    org_id: UUID | Unset = UNSET,
) -> AdsServerEventsReceived | Error | None:
    """The server events API — send a conversion once; it goes to every connected network.

     Gated on `ads.manage`; audit action `ads.server_events_received`.
    docs/1006.d/features/za-129-server-events.md, za-129. Your server sends each conversion ONCE with
    your own `event_id`; it is stored once per organisation (a retry or a double send is a duplicate,
    listed in `duplicate_event_ids`) and then fanned out, in the background, to every connected ad
    account of the organisation (Google Ads offline / enhanced conversions, Microsoft offline
    conversions, the Meta Conversions API, the X Conversion API). `event_id` is the transaction / event
    id every network receives, so no network counts one conversion twice — send the same id from your
    browser pixel to dedupe the pair. A plain `email` is SHA-256-hashed at the door and dropped; never
    send other personal data. `consent` is kept as sent: Google receives it, and Meta and X are never
    sent an event whose consent is `DENIED`. Money is integer minor units plus an ISO 4217 currency. Up
    to 500 events per request (no limit on requests). Uploads follow each account's tracking settings
    (an upload action per kind, recovery on) and stop while an account is paused or its kill switch is
    on, or the subscription is not in good standing — they resume by themselves. `202` when any event
    was new; `200` when all were duplicates. A long-lived API key (`zdk_…`) holding `ads.manage` in the
    organisation authenticates here.

    Args:
        org_id (UUID | Unset):
        body (SendAdsServerEventsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsServerEventsReceived | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
