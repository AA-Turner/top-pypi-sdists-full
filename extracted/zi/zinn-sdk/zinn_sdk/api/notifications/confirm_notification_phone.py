from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.confirm_notification_phone_body import ConfirmNotificationPhoneBody
from ...models.error import Error
from ...models.notification_phone_state import NotificationPhoneState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ConfirmNotificationPhoneBody,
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
        "url": "/v1/notification-phone/confirm",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | NotificationPhoneState | None:
    if response.status_code == 200:
        response_200 = NotificationPhoneState.from_dict(response.json())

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
) -> Response[Error | NotificationPhoneState]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmNotificationPhoneBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NotificationPhoneState]:
    """Confirm the code; my number is connected with every topic off.

     A code works once, for ten minutes, and five wrong tries spend it. On success each asked channel
    becomes a `kind=sms` or `kind=whatsapp` notification connection owned by me, with every topic off
    until I turn it on.

    Args:
        org_id (UUID | Unset):
        body (ConfirmNotificationPhoneBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NotificationPhoneState]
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
    body: ConfirmNotificationPhoneBody,
    org_id: UUID | Unset = UNSET,
) -> Error | NotificationPhoneState | None:
    """Confirm the code; my number is connected with every topic off.

     A code works once, for ten minutes, and five wrong tries spend it. On success each asked channel
    becomes a `kind=sms` or `kind=whatsapp` notification connection owned by me, with every topic off
    until I turn it on.

    Args:
        org_id (UUID | Unset):
        body (ConfirmNotificationPhoneBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NotificationPhoneState
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmNotificationPhoneBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NotificationPhoneState]:
    """Confirm the code; my number is connected with every topic off.

     A code works once, for ten minutes, and five wrong tries spend it. On success each asked channel
    becomes a `kind=sms` or `kind=whatsapp` notification connection owned by me, with every topic off
    until I turn it on.

    Args:
        org_id (UUID | Unset):
        body (ConfirmNotificationPhoneBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NotificationPhoneState]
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
    body: ConfirmNotificationPhoneBody,
    org_id: UUID | Unset = UNSET,
) -> Error | NotificationPhoneState | None:
    """Confirm the code; my number is connected with every topic off.

     A code works once, for ten minutes, and five wrong tries spend it. On success each asked channel
    becomes a `kind=sms` or `kind=whatsapp` notification connection owned by me, with every topic off
    until I turn it on.

    Args:
        org_id (UUID | Unset):
        body (ConfirmNotificationPhoneBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NotificationPhoneState
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
