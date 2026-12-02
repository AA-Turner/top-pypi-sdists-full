from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.confirm_notification_recipient_body import ConfirmNotificationRecipientBody
from ...models.confirm_notification_recipient_response_200 import ConfirmNotificationRecipientResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ConfirmNotificationRecipientBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/notification-connections/confirm",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConfirmNotificationRecipientResponse200 | None:
    if response.status_code == 200:
        response_200 = ConfirmNotificationRecipientResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConfirmNotificationRecipientResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmNotificationRecipientBody,
) -> Response[ConfirmNotificationRecipientResponse200]:
    """Confirm you want an organisation's notifications at this address.

     The double opt-in click. Until it happens nothing is routed to the address - a billing notification
    carries an amount, a legal address and a VAT identity, so a mistyped address is a disclosure and the
    person who mistyped it is the one who cannot notice.

    Single-use and expiring.

    Args:
        body (ConfirmNotificationRecipientBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConfirmNotificationRecipientResponse200]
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
    client: AuthenticatedClient | Client,
    body: ConfirmNotificationRecipientBody,
) -> ConfirmNotificationRecipientResponse200 | None:
    """Confirm you want an organisation's notifications at this address.

     The double opt-in click. Until it happens nothing is routed to the address - a billing notification
    carries an amount, a legal address and a VAT identity, so a mistyped address is a disclosure and the
    person who mistyped it is the one who cannot notice.

    Single-use and expiring.

    Args:
        body (ConfirmNotificationRecipientBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConfirmNotificationRecipientResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmNotificationRecipientBody,
) -> Response[ConfirmNotificationRecipientResponse200]:
    """Confirm you want an organisation's notifications at this address.

     The double opt-in click. Until it happens nothing is routed to the address - a billing notification
    carries an amount, a legal address and a VAT identity, so a mistyped address is a disclosure and the
    person who mistyped it is the one who cannot notice.

    Single-use and expiring.

    Args:
        body (ConfirmNotificationRecipientBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConfirmNotificationRecipientResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmNotificationRecipientBody,
) -> ConfirmNotificationRecipientResponse200 | None:
    """Confirm you want an organisation's notifications at this address.

     The double opt-in click. Until it happens nothing is routed to the address - a billing notification
    carries an amount, a legal address and a VAT identity, so a mistyped address is a disclosure and the
    person who mistyped it is the one who cannot notice.

    Single-use and expiring.

    Args:
        body (ConfirmNotificationRecipientBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConfirmNotificationRecipientResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
