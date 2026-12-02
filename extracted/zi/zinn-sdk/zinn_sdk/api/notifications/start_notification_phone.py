from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_notification_phone_body import StartNotificationPhoneBody
from ...models.start_notification_phone_response_201 import StartNotificationPhoneResponse201
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: StartNotificationPhoneBody,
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
        "url": "/v1/notification-phone/start",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartNotificationPhoneResponse201 | None:
    if response.status_code == 201:
        response_201 = StartNotificationPhoneResponse201.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartNotificationPhoneResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartNotificationPhoneBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | StartNotificationPhoneResponse201]:
    """Text a six-digit code to my number.

     Sends one code to the number by text message (and on WhatsApp when only WhatsApp is asked for).
    `consent` must be true: it records that I agreed to receive alert texts on this number (the wording
    version is `consent_text_version`). Refused when the channel is unavailable, the number's country is
    not open, the organisation is white-label or not in good standing, or too many codes were asked for
    (429). No topic is switched on by this: every topic stays off for texts until I turn it on in the
    routing grid. A +1 (US/Canada) number is single opt-in: no code is sent; the number is connected at
    once, one confirmation text is sent, and `confirmed` is true (skip the confirm step). A +1 number is
    texted only account notices (payments, orders, mail DNS action needed); its connection carries
    `us_ca_limited`.

    Args:
        org_id (UUID | Unset):
        body (StartNotificationPhoneBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartNotificationPhoneResponse201]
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
    body: StartNotificationPhoneBody,
    org_id: UUID | Unset = UNSET,
) -> Error | StartNotificationPhoneResponse201 | None:
    """Text a six-digit code to my number.

     Sends one code to the number by text message (and on WhatsApp when only WhatsApp is asked for).
    `consent` must be true: it records that I agreed to receive alert texts on this number (the wording
    version is `consent_text_version`). Refused when the channel is unavailable, the number's country is
    not open, the organisation is white-label or not in good standing, or too many codes were asked for
    (429). No topic is switched on by this: every topic stays off for texts until I turn it on in the
    routing grid. A +1 (US/Canada) number is single opt-in: no code is sent; the number is connected at
    once, one confirmation text is sent, and `confirmed` is true (skip the confirm step). A +1 number is
    texted only account notices (payments, orders, mail DNS action needed); its connection carries
    `us_ca_limited`.

    Args:
        org_id (UUID | Unset):
        body (StartNotificationPhoneBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartNotificationPhoneResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartNotificationPhoneBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | StartNotificationPhoneResponse201]:
    """Text a six-digit code to my number.

     Sends one code to the number by text message (and on WhatsApp when only WhatsApp is asked for).
    `consent` must be true: it records that I agreed to receive alert texts on this number (the wording
    version is `consent_text_version`). Refused when the channel is unavailable, the number's country is
    not open, the organisation is white-label or not in good standing, or too many codes were asked for
    (429). No topic is switched on by this: every topic stays off for texts until I turn it on in the
    routing grid. A +1 (US/Canada) number is single opt-in: no code is sent; the number is connected at
    once, one confirmation text is sent, and `confirmed` is true (skip the confirm step). A +1 number is
    texted only account notices (payments, orders, mail DNS action needed); its connection carries
    `us_ca_limited`.

    Args:
        org_id (UUID | Unset):
        body (StartNotificationPhoneBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartNotificationPhoneResponse201]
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
    body: StartNotificationPhoneBody,
    org_id: UUID | Unset = UNSET,
) -> Error | StartNotificationPhoneResponse201 | None:
    """Text a six-digit code to my number.

     Sends one code to the number by text message (and on WhatsApp when only WhatsApp is asked for).
    `consent` must be true: it records that I agreed to receive alert texts on this number (the wording
    version is `consent_text_version`). Refused when the channel is unavailable, the number's country is
    not open, the organisation is white-label or not in good standing, or too many codes were asked for
    (429). No topic is switched on by this: every topic stays off for texts until I turn it on in the
    routing grid. A +1 (US/Canada) number is single opt-in: no code is sent; the number is connected at
    once, one confirmation text is sent, and `confirmed` is true (skip the confirm step). A +1 number is
    texted only account notices (payments, orders, mail DNS action needed); its connection carries
    `us_ca_limited`.

    Args:
        org_id (UUID | Unset):
        body (StartNotificationPhoneBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartNotificationPhoneResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
