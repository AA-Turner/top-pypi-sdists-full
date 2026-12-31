from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cancel_app_visitor_booking_body import CancelAppVisitorBookingBody
from ...models.cancel_app_visitor_booking_response_200 import CancelAppVisitorBookingResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: CancelAppVisitorBookingBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/app-signin/bookings",
    }

    _kwargs["data"] = body.to_dict()
    headers["Content-Type"] = "application/x-www-form-urlencoded"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | CancelAppVisitorBookingResponse200 | None:
    if response.status_code == 200:
        response_200 = CancelAppVisitorBookingResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 303:
        response_303 = cast(Any, None)
        return response_303

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 403:
        response_403 = cast(Any, None)
        return response_403

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if response.status_code == 409:
        response_409 = cast(Any, None)
        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | CancelAppVisitorBookingResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CancelAppVisitorBookingBody,
) -> Response[Any | CancelAppVisitorBookingResponse200]:
    """Cancel a booking as the visitor who made it.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        body (CancelAppVisitorBookingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CancelAppVisitorBookingResponse200]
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
    body: CancelAppVisitorBookingBody,
) -> Any | CancelAppVisitorBookingResponse200 | None:
    """Cancel a booking as the visitor who made it.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        body (CancelAppVisitorBookingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CancelAppVisitorBookingResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CancelAppVisitorBookingBody,
) -> Response[Any | CancelAppVisitorBookingResponse200]:
    """Cancel a booking as the visitor who made it.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        body (CancelAppVisitorBookingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CancelAppVisitorBookingResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CancelAppVisitorBookingBody,
) -> Any | CancelAppVisitorBookingResponse200 | None:
    """Cancel a booking as the visitor who made it.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        body (CancelAppVisitorBookingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CancelAppVisitorBookingResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
