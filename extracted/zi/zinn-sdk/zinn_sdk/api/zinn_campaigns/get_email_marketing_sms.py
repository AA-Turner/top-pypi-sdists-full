from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_sms import EmailMarketingSms
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/sms",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingSms | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingSms.from_dict(response.json())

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
) -> Response[EmailMarketingSms | Error]:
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
) -> Response[EmailMarketingSms | Error]:
    """What the SMS screen needs — open?, paused?, credit balance and prices.

     Gated on `email_marketing.view`. `open` is true only when Zinn® Campaigns AND its SMS channel are
    open to this organisation (both ship off; pilot organisations first). `paused` is true while this
    organisation's SMS is paused by the spike guard (staff resume it). `prices` lists every country SMS
    can be sent to today with the price per message part in US dollar micros — the measured provider
    rate plus the margin row, the same figure the send charges. A country that needs a registered sender
    first (the US, India, the UAE, Saudi Arabia …) is not listed — unless this organisation's own
    approved registration opened it (US 10DLC, `/v1/email-marketing/sms/registrations/us`). Messages are
    paid from the Zinn® credit balance before they are sent. Texts go out under the organisation's OWN
    name: `sender_id` (set with `PUT /v1/email-marketing/sms/sender-id`) in `sender_id_countries`, else
    its own registered number; never Zinn®'s numbers or names.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSms | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSms | Error | None:
    """What the SMS screen needs — open?, paused?, credit balance and prices.

     Gated on `email_marketing.view`. `open` is true only when Zinn® Campaigns AND its SMS channel are
    open to this organisation (both ship off; pilot organisations first). `paused` is true while this
    organisation's SMS is paused by the spike guard (staff resume it). `prices` lists every country SMS
    can be sent to today with the price per message part in US dollar micros — the measured provider
    rate plus the margin row, the same figure the send charges. A country that needs a registered sender
    first (the US, India, the UAE, Saudi Arabia …) is not listed — unless this organisation's own
    approved registration opened it (US 10DLC, `/v1/email-marketing/sms/registrations/us`). Messages are
    paid from the Zinn® credit balance before they are sent. Texts go out under the organisation's OWN
    name: `sender_id` (set with `PUT /v1/email-marketing/sms/sender-id`) in `sender_id_countries`, else
    its own registered number; never Zinn®'s numbers or names.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSms | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSms | Error]:
    """What the SMS screen needs — open?, paused?, credit balance and prices.

     Gated on `email_marketing.view`. `open` is true only when Zinn® Campaigns AND its SMS channel are
    open to this organisation (both ship off; pilot organisations first). `paused` is true while this
    organisation's SMS is paused by the spike guard (staff resume it). `prices` lists every country SMS
    can be sent to today with the price per message part in US dollar micros — the measured provider
    rate plus the margin row, the same figure the send charges. A country that needs a registered sender
    first (the US, India, the UAE, Saudi Arabia …) is not listed — unless this organisation's own
    approved registration opened it (US 10DLC, `/v1/email-marketing/sms/registrations/us`). Messages are
    paid from the Zinn® credit balance before they are sent. Texts go out under the organisation's OWN
    name: `sender_id` (set with `PUT /v1/email-marketing/sms/sender-id`) in `sender_id_countries`, else
    its own registered number; never Zinn®'s numbers or names.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSms | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSms | Error | None:
    """What the SMS screen needs — open?, paused?, credit balance and prices.

     Gated on `email_marketing.view`. `open` is true only when Zinn® Campaigns AND its SMS channel are
    open to this organisation (both ship off; pilot organisations first). `paused` is true while this
    organisation's SMS is paused by the spike guard (staff resume it). `prices` lists every country SMS
    can be sent to today with the price per message part in US dollar micros — the measured provider
    rate plus the margin row, the same figure the send charges. A country that needs a registered sender
    first (the US, India, the UAE, Saudi Arabia …) is not listed — unless this organisation's own
    approved registration opened it (US 10DLC, `/v1/email-marketing/sms/registrations/us`). Messages are
    paid from the Zinn® credit balance before they are sent. Texts go out under the organisation's OWN
    name: `sender_id` (set with `PUT /v1/email-marketing/sms/sender-id`) in `sender_id_countries`, else
    its own registered number; never Zinn®'s numbers or names.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSms | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
