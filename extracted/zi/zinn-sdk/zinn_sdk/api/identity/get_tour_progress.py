from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tour_progress import TourProgress
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/me/tour-progress",
    }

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
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TourProgress]:
    """Where this person is in each product tour.

     P1-074. Product-tour progress is held on the account, not in one browser, so a reload, a second
    browser or a second device resumes a tour at the step it was left, and Help can offer Resume and
    Restart. A tour that was never started is absent from `tours`. Needs a user session; an API key is
    refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TourProgress]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TourProgress | None:
    """Where this person is in each product tour.

     P1-074. Product-tour progress is held on the account, not in one browser, so a reload, a second
    browser or a second device resumes a tour at the step it was left, and Help can offer Resume and
    Restart. A tour that was never started is absent from `tours`. Needs a user session; an API key is
    refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TourProgress
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TourProgress]:
    """Where this person is in each product tour.

     P1-074. Product-tour progress is held on the account, not in one browser, so a reload, a second
    browser or a second device resumes a tour at the step it was left, and Help can offer Resume and
    Restart. A tour that was never started is absent from `tours`. Needs a user session; an API key is
    refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TourProgress]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TourProgress | None:
    """Where this person is in each product tour.

     P1-074. Product-tour progress is held on the account, not in one browser, so a reload, a second
    browser or a second device resumes a tour at the step it was left, and Help can offer Resume and
    Restart. A tour that was never started is absent from `tours`. Needs a user session; an API key is
    refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TourProgress
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
