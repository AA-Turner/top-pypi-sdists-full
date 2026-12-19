from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_push_device_notifications_response_200 import ListPushDeviceNotificationsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    device_id: UUID,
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
        "url": "/v1/me/push-devices/{device_id}/notifications".format(
            device_id=quote(str(device_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListPushDeviceNotificationsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPushDeviceNotificationsResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListPushDeviceNotificationsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListPushDeviceNotificationsResponse200]:
    """The alerts this phone was sent, newest first.

     The phone's own delivery history for the last 30 days (at most 100), so a push that was swiped away
    can still be read and opened in the app. `link` is the same link the e-mail's button carries (empty
    when the event has none); the app opens its native screen for it. Only pushes addressed to this
    device are listed, including a staff member's alerts about other organisations' events.

    Args:
        device_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPushDeviceNotificationsResponse200]
    """

    kwargs = _get_kwargs(
        device_id=device_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListPushDeviceNotificationsResponse200 | None:
    """The alerts this phone was sent, newest first.

     The phone's own delivery history for the last 30 days (at most 100), so a push that was swiped away
    can still be read and opened in the app. `link` is the same link the e-mail's button carries (empty
    when the event has none); the app opens its native screen for it. Only pushes addressed to this
    device are listed, including a staff member's alerts about other organisations' events.

    Args:
        device_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPushDeviceNotificationsResponse200
    """

    return sync_detailed(
        device_id=device_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListPushDeviceNotificationsResponse200]:
    """The alerts this phone was sent, newest first.

     The phone's own delivery history for the last 30 days (at most 100), so a push that was swiped away
    can still be read and opened in the app. `link` is the same link the e-mail's button carries (empty
    when the event has none); the app opens its native screen for it. Only pushes addressed to this
    device are listed, including a staff member's alerts about other organisations' events.

    Args:
        device_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPushDeviceNotificationsResponse200]
    """

    kwargs = _get_kwargs(
        device_id=device_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListPushDeviceNotificationsResponse200 | None:
    """The alerts this phone was sent, newest first.

     The phone's own delivery history for the last 30 days (at most 100), so a push that was swiped away
    can still be read and opened in the app. `link` is the same link the e-mail's button carries (empty
    when the event has none); the app opens its native screen for it. Only pushes addressed to this
    device are listed, including a staff member's alerts about other organisations' events.

    Args:
        device_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPushDeviceNotificationsResponse200
    """

    return (
        await asyncio_detailed(
            device_id=device_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
