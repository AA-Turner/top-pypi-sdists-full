from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.notification_connection_delivery_page import NotificationConnectionDeliveryPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params["cursor"] = cursor

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/notification-connections/{connection_id}/deliveries".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | NotificationConnectionDeliveryPage | None:
    if response.status_code == 200:
        response_200 = NotificationConnectionDeliveryPage.from_dict(response.json())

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
) -> Response[Error | NotificationConnectionDeliveryPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NotificationConnectionDeliveryPage]:
    """A webhook destination's delivery log.

     Every delivery to this destination, newest first: each event sent and each Test press, with its
    status, how many attempts it has taken, the endpoint's last HTTP answer and when. A failed delivery
    is retried with backoff - after 1, 5, 25, 125 and 625 minutes, six attempts in all - and is then
    given up as `failed`. Rows are kept for 30 days.

    A row's `id` is the `X-Zinn-Delivery` header the endpoint received. Every retry of one delivery
    carries the SAME id (re-signed with a fresh `X-Zinn-Timestamp`), and every new delivery - including
    every Test press - has a new one, so a receiver can dedupe on it safely.

    Args:
        connection_id (UUID):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NotificationConnectionDeliveryPage]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        limit=limit,
        cursor=cursor,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | NotificationConnectionDeliveryPage | None:
    """A webhook destination's delivery log.

     Every delivery to this destination, newest first: each event sent and each Test press, with its
    status, how many attempts it has taken, the endpoint's last HTTP answer and when. A failed delivery
    is retried with backoff - after 1, 5, 25, 125 and 625 minutes, six attempts in all - and is then
    given up as `failed`. Rows are kept for 30 days.

    A row's `id` is the `X-Zinn-Delivery` header the endpoint received. Every retry of one delivery
    carries the SAME id (re-signed with a fresh `X-Zinn-Timestamp`), and every new delivery - including
    every Test press - has a new one, so a receiver can dedupe on it safely.

    Args:
        connection_id (UUID):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NotificationConnectionDeliveryPage
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        limit=limit,
        cursor=cursor,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NotificationConnectionDeliveryPage]:
    """A webhook destination's delivery log.

     Every delivery to this destination, newest first: each event sent and each Test press, with its
    status, how many attempts it has taken, the endpoint's last HTTP answer and when. A failed delivery
    is retried with backoff - after 1, 5, 25, 125 and 625 minutes, six attempts in all - and is then
    given up as `failed`. Rows are kept for 30 days.

    A row's `id` is the `X-Zinn-Delivery` header the endpoint received. Every retry of one delivery
    carries the SAME id (re-signed with a fresh `X-Zinn-Timestamp`), and every new delivery - including
    every Test press - has a new one, so a receiver can dedupe on it safely.

    Args:
        connection_id (UUID):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NotificationConnectionDeliveryPage]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        limit=limit,
        cursor=cursor,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | NotificationConnectionDeliveryPage | None:
    """A webhook destination's delivery log.

     Every delivery to this destination, newest first: each event sent and each Test press, with its
    status, how many attempts it has taken, the endpoint's last HTTP answer and when. A failed delivery
    is retried with backoff - after 1, 5, 25, 125 and 625 minutes, six attempts in all - and is then
    given up as `failed`. Rows are kept for 30 days.

    A row's `id` is the `X-Zinn-Delivery` header the endpoint received. Every retry of one delivery
    carries the SAME id (re-signed with a fresh `X-Zinn-Timestamp`), and every new delivery - including
    every Test press - has a new one, so a receiver can dedupe on it safely.

    Args:
        connection_id (UUID):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NotificationConnectionDeliveryPage
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            limit=limit,
            cursor=cursor,
            org_id=org_id,
        )
    ).parsed
