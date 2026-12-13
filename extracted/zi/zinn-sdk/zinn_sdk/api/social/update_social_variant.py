from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_calendar_item import SocialCalendarItem
from ...models.social_variant_update import SocialVariantUpdate
from ...types import Response


def _get_kwargs(
    variant_id: UUID,
    *,
    body: SocialVariantUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/social/variants/{variant_id}".format(
            variant_id=quote(str(variant_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialCalendarItem | None:
    if response.status_code == 200:
        response_200 = SocialCalendarItem.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialCalendarItem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    variant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialVariantUpdate,
) -> Response[Error | SocialCalendarItem]:
    """Edit one channel's copy, or move it to a new time (calendar drag-and-drop).

     Only a draft, scheduled or failed variant can change. A new `scheduled_at` (re)queues a scheduled or
    failed variant; a draft stays a draft (planned on the calendar, never posted until it is scheduled).

    Args:
        variant_id (UUID):
        body (SocialVariantUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialCalendarItem]
    """

    kwargs = _get_kwargs(
        variant_id=variant_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    variant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialVariantUpdate,
) -> Error | SocialCalendarItem | None:
    """Edit one channel's copy, or move it to a new time (calendar drag-and-drop).

     Only a draft, scheduled or failed variant can change. A new `scheduled_at` (re)queues a scheduled or
    failed variant; a draft stays a draft (planned on the calendar, never posted until it is scheduled).

    Args:
        variant_id (UUID):
        body (SocialVariantUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialCalendarItem
    """

    return sync_detailed(
        variant_id=variant_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    variant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialVariantUpdate,
) -> Response[Error | SocialCalendarItem]:
    """Edit one channel's copy, or move it to a new time (calendar drag-and-drop).

     Only a draft, scheduled or failed variant can change. A new `scheduled_at` (re)queues a scheduled or
    failed variant; a draft stays a draft (planned on the calendar, never posted until it is scheduled).

    Args:
        variant_id (UUID):
        body (SocialVariantUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialCalendarItem]
    """

    kwargs = _get_kwargs(
        variant_id=variant_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    variant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialVariantUpdate,
) -> Error | SocialCalendarItem | None:
    """Edit one channel's copy, or move it to a new time (calendar drag-and-drop).

     Only a draft, scheduled or failed variant can change. A new `scheduled_at` (re)queues a scheduled or
    failed variant; a draft stays a draft (planned on the calendar, never posted until it is scheduled).

    Args:
        variant_id (UUID):
        body (SocialVariantUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialCalendarItem
    """

    return (
        await asyncio_detailed(
            variant_id=variant_id,
            client=client,
            body=body,
        )
    ).parsed
