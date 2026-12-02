from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_rate_page import TimeRatePage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["include_archived"] = include_archived

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/time/rates",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeRatePage | None:
    if response.status_code == 200:
        response_200 = TimeRatePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TimeRatePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeRatePage]:
    """The agency's rate cards.

     Resolution is most-specific-first — **task → project → client → organisation default** — taking the
    newest card whose `effective_from` is on or before the **work's** date.

    ⛔⛔ Against the work's date, never against today. An agency that raises its rate on the 1st must
    still bill last month at last month's rate; resolving on `now()` silently re-prices every unbilled
    hour behind it, upward, which is the direction nobody checks.

    Args:
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeRatePage]
    """

    kwargs = _get_kwargs(
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeRatePage | None:
    """The agency's rate cards.

     Resolution is most-specific-first — **task → project → client → organisation default** — taking the
    newest card whose `effective_from` is on or before the **work's** date.

    ⛔⛔ Against the work's date, never against today. An agency that raises its rate on the 1st must
    still bill last month at last month's rate; resolving on `now()` silently re-prices every unbilled
    hour behind it, upward, which is the direction nobody checks.

    Args:
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeRatePage
    """

    return sync_detailed(
        client=client,
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeRatePage]:
    """The agency's rate cards.

     Resolution is most-specific-first — **task → project → client → organisation default** — taking the
    newest card whose `effective_from` is on or before the **work's** date.

    ⛔⛔ Against the work's date, never against today. An agency that raises its rate on the 1st must
    still bill last month at last month's rate; resolving on `now()` silently re-prices every unbilled
    hour behind it, upward, which is the direction nobody checks.

    Args:
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeRatePage]
    """

    kwargs = _get_kwargs(
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeRatePage | None:
    """The agency's rate cards.

     Resolution is most-specific-first — **task → project → client → organisation default** — taking the
    newest card whose `effective_from` is on or before the **work's** date.

    ⛔⛔ Against the work's date, never against today. An agency that raises its rate on the 1st must
    still bill last month at last month's rate; resolving on `now()` silently re-prices every unbilled
    hour behind it, upward, which is the direction nobody checks.

    Args:
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeRatePage
    """

    return (
        await asyncio_detailed(
            client=client,
            include_archived=include_archived,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
