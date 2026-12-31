from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_booking_list import ContainerBookingList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    after: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/booking/bookings".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerBookingList | Error | None:
    if response.status_code == 200:
        response_200 = ContainerBookingList.from_dict(response.json())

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
) -> Response[ContainerBookingList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
) -> Response[ContainerBookingList | Error]:
    """List upcoming bookings.

     Gated on `hosting.deploy.manage`. Earliest first, 50 at a time, with the visitor's address.

    Args:
        app_id (UUID):
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerBookingList | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        after=after,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
) -> ContainerBookingList | Error | None:
    """List upcoming bookings.

     Gated on `hosting.deploy.manage`. Earliest first, 50 at a time, with the visitor's address.

    Args:
        app_id (UUID):
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerBookingList | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        after=after,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
) -> Response[ContainerBookingList | Error]:
    """List upcoming bookings.

     Gated on `hosting.deploy.manage`. Earliest first, 50 at a time, with the visitor's address.

    Args:
        app_id (UUID):
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerBookingList | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        after=after,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
) -> ContainerBookingList | Error | None:
    """List upcoming bookings.

     Gated on `hosting.deploy.manage`. Earliest first, 50 at a time, with the visitor's address.

    Args:
        app_id (UUID):
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerBookingList | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            after=after,
        )
    ).parsed
