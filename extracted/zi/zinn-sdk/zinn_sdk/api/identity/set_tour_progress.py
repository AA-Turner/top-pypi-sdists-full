from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_tour_progress_body import SetTourProgressBody
from ...models.tour_progress import TourProgress
from ...types import Response


def _get_kwargs(
    tour_id: str,
    *,
    body: SetTourProgressBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/me/tour-progress/{tour_id}".format(
            tour_id=quote(str(tour_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TourProgress | None:
    if response.status_code == 200:
        response_200 = TourProgress.from_dict(response.json())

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
) -> Response[Error | TourProgress]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tour_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetTourProgressBody,
) -> Response[Error | TourProgress]:
    """Record the step and status of one product tour.

     P1-074. Sets this tour's zero-based `step` and its `status`: `active` while it is on screen,
    `dismissed` when the person closed it early, `completed` when they finished it. Idempotent by
    construction, so it takes no `Idempotency-Key`. One person keeps at most 32 tours.

    Args:
        tour_id (str):
        body (SetTourProgressBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TourProgress]
    """

    kwargs = _get_kwargs(
        tour_id=tour_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tour_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetTourProgressBody,
) -> Error | TourProgress | None:
    """Record the step and status of one product tour.

     P1-074. Sets this tour's zero-based `step` and its `status`: `active` while it is on screen,
    `dismissed` when the person closed it early, `completed` when they finished it. Idempotent by
    construction, so it takes no `Idempotency-Key`. One person keeps at most 32 tours.

    Args:
        tour_id (str):
        body (SetTourProgressBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TourProgress
    """

    return sync_detailed(
        tour_id=tour_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    tour_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetTourProgressBody,
) -> Response[Error | TourProgress]:
    """Record the step and status of one product tour.

     P1-074. Sets this tour's zero-based `step` and its `status`: `active` while it is on screen,
    `dismissed` when the person closed it early, `completed` when they finished it. Idempotent by
    construction, so it takes no `Idempotency-Key`. One person keeps at most 32 tours.

    Args:
        tour_id (str):
        body (SetTourProgressBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TourProgress]
    """

    kwargs = _get_kwargs(
        tour_id=tour_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tour_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetTourProgressBody,
) -> Error | TourProgress | None:
    """Record the step and status of one product tour.

     P1-074. Sets this tour's zero-based `step` and its `status`: `active` while it is on screen,
    `dismissed` when the person closed it early, `completed` when they finished it. Idempotent by
    construction, so it takes no `Idempotency-Key`. One person keeps at most 32 tours.

    Args:
        tour_id (str):
        body (SetTourProgressBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TourProgress
    """

    return (
        await asyncio_detailed(
            tour_id=tour_id,
            client=client,
            body=body,
        )
    ).parsed
