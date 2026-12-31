from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_booking import ContainerBooking
from ...models.container_booking_service_change import ContainerBookingServiceChange
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    service_id: UUID,
    *,
    body: ContainerBookingServiceChange,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/containers/{app_id}/booking/services/{service_id}".format(
            app_id=quote(str(app_id), safe=""),
            service_id=quote(str(service_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerBooking | Error | None:
    if response.status_code == 200:
        response_200 = ContainerBooking.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerBooking | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ContainerBookingServiceChange,
) -> Response[ContainerBooking | Error]:
    """Change a bookable service.

     Gated on `hosting.deploy.manage`. Bookings already made keep their length.

    Args:
        app_id (UUID):
        service_id (UUID):
        body (ContainerBookingServiceChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerBooking | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        service_id=service_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ContainerBookingServiceChange,
) -> ContainerBooking | Error | None:
    """Change a bookable service.

     Gated on `hosting.deploy.manage`. Bookings already made keep their length.

    Args:
        app_id (UUID):
        service_id (UUID):
        body (ContainerBookingServiceChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerBooking | Error
    """

    return sync_detailed(
        app_id=app_id,
        service_id=service_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ContainerBookingServiceChange,
) -> Response[ContainerBooking | Error]:
    """Change a bookable service.

     Gated on `hosting.deploy.manage`. Bookings already made keep their length.

    Args:
        app_id (UUID):
        service_id (UUID):
        body (ContainerBookingServiceChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerBooking | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        service_id=service_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ContainerBookingServiceChange,
) -> ContainerBooking | Error | None:
    """Change a bookable service.

     Gated on `hosting.deploy.manage`. Bookings already made keep their length.

    Args:
        app_id (UUID):
        service_id (UUID):
        body (ContainerBookingServiceChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerBooking | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            service_id=service_id,
            client=client,
            body=body,
        )
    ).parsed
