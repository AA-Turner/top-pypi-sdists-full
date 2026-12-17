from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/analytics/export",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[Error | str]:
    """Every Zinn® Social post published in the last N days as a CSV file.

     One row per published post (newest first): posted_at, network, post_id, post_url, text (first 140
    characters), likes, comments, shares, quotes, views and Zinn® short-link clicks. The same figures as
    GET /v1/social/analytics. A count the network does not give is an EMPTY cell, never 0. A text cell
    starting with = + - or @ is prefixed with an apostrophe so a spreadsheet never runs it as a formula.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Error | str | None:
    """Every Zinn® Social post published in the last N days as a CSV file.

     One row per published post (newest first): posted_at, network, post_id, post_url, text (first 140
    characters), likes, comments, shares, quotes, views and Zinn® short-link clicks. The same figures as
    GET /v1/social/analytics. A count the network does not give is an EMPTY cell, never 0. A text cell
    starting with = + - or @ is prefixed with an apostrophe so a spreadsheet never runs it as a formula.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[Error | str]:
    """Every Zinn® Social post published in the last N days as a CSV file.

     One row per published post (newest first): posted_at, network, post_id, post_url, text (first 140
    characters), likes, comments, shares, quotes, views and Zinn® short-link clicks. The same figures as
    GET /v1/social/analytics. A count the network does not give is an EMPTY cell, never 0. A text cell
    starting with = + - or @ is prefixed with an apostrophe so a spreadsheet never runs it as a formula.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Error | str | None:
    """Every Zinn® Social post published in the last N days as a CSV file.

     One row per published post (newest first): posted_at, network, post_id, post_url, text (first 140
    characters), likes, comments, shares, quotes, views and Zinn® short-link clicks. The same figures as
    GET /v1/social/analytics. A count the network does not give is an EMPTY cell, never 0. A text cell
    starting with = + - or @ is prefixed with an apostrophe so a spreadsheet never runs it as a formula.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
        )
    ).parsed
