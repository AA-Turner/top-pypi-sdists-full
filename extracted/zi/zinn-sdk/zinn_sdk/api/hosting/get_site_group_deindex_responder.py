from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deindex_responder import DeindexResponder
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    group_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/site-groups/{group_id}/deindex-responder".format(
            group_id=quote(str(group_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeindexResponder | Error | None:
    if response.status_code == 200:
        response_200 = DeindexResponder.from_dict(response.json())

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
) -> Response[DeindexResponder | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    group_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DeindexResponder | Error]:
    """The Deindex Responder switch for one network.

     Off unless switched on. Once on, a site of the network whose free daily index readings say "not
    indexed" for `wait_days` days in a row, and that a paid second check also finds absent, is taken out
    of the network's link placement by itself and the customer is told every time. The paid check runs
    only after a first "not indexed" reading, at most `checks_per_day` a day; a healthy site costs
    nothing. Only `page_allowance` sites (the sum of the bought Deindex Responder packs) are watched.
    Gated on `sites.view`; 404 for a group in another tenant.

    Args:
        group_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeindexResponder | Error]
    """

    kwargs = _get_kwargs(
        group_id=group_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    group_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DeindexResponder | Error | None:
    """The Deindex Responder switch for one network.

     Off unless switched on. Once on, a site of the network whose free daily index readings say "not
    indexed" for `wait_days` days in a row, and that a paid second check also finds absent, is taken out
    of the network's link placement by itself and the customer is told every time. The paid check runs
    only after a first "not indexed" reading, at most `checks_per_day` a day; a healthy site costs
    nothing. Only `page_allowance` sites (the sum of the bought Deindex Responder packs) are watched.
    Gated on `sites.view`; 404 for a group in another tenant.

    Args:
        group_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeindexResponder | Error
    """

    return sync_detailed(
        group_id=group_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    group_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DeindexResponder | Error]:
    """The Deindex Responder switch for one network.

     Off unless switched on. Once on, a site of the network whose free daily index readings say "not
    indexed" for `wait_days` days in a row, and that a paid second check also finds absent, is taken out
    of the network's link placement by itself and the customer is told every time. The paid check runs
    only after a first "not indexed" reading, at most `checks_per_day` a day; a healthy site costs
    nothing. Only `page_allowance` sites (the sum of the bought Deindex Responder packs) are watched.
    Gated on `sites.view`; 404 for a group in another tenant.

    Args:
        group_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeindexResponder | Error]
    """

    kwargs = _get_kwargs(
        group_id=group_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    group_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DeindexResponder | Error | None:
    """The Deindex Responder switch for one network.

     Off unless switched on. Once on, a site of the network whose free daily index readings say "not
    indexed" for `wait_days` days in a row, and that a paid second check also finds absent, is taken out
    of the network's link placement by itself and the customer is told every time. The paid check runs
    only after a first "not indexed" reading, at most `checks_per_day` a day; a healthy site costs
    nothing. Only `page_allowance` sites (the sum of the bought Deindex Responder packs) are watched.
    Gated on `sites.view`; 404 for a group in another tenant.

    Args:
        group_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeindexResponder | Error
    """

    return (
        await asyncio_detailed(
            group_id=group_id,
            client=client,
        )
    ).parsed
