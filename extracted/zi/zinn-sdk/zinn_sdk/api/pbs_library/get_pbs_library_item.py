from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pbs_library_item_detail import PbsLibraryItemDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    item_id: UUID,
    *,
    team: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_team: str | Unset = UNSET
    if not isinstance(team, Unset):
        json_team = str(team)
    params["team"] = json_team

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/pbs-library/items/{item_id}".format(
            item_id=quote(str(item_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PbsLibraryItemDetail | None:
    if response.status_code == 200:
        response_200 = PbsLibraryItemDetail.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PbsLibraryItemDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    item_id: UUID,
    *,
    client: AuthenticatedClient,
    team: UUID | Unset = UNSET,
) -> Response[Error | PbsLibraryItemDetail]:
    """Load one saved design with its content.

    Args:
        item_id (UUID):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsLibraryItemDetail]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
        team=team,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    item_id: UUID,
    *,
    client: AuthenticatedClient,
    team: UUID | Unset = UNSET,
) -> Error | PbsLibraryItemDetail | None:
    """Load one saved design with its content.

    Args:
        item_id (UUID):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsLibraryItemDetail
    """

    return sync_detailed(
        item_id=item_id,
        client=client,
        team=team,
    ).parsed


async def asyncio_detailed(
    item_id: UUID,
    *,
    client: AuthenticatedClient,
    team: UUID | Unset = UNSET,
) -> Response[Error | PbsLibraryItemDetail]:
    """Load one saved design with its content.

    Args:
        item_id (UUID):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsLibraryItemDetail]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
        team=team,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    item_id: UUID,
    *,
    client: AuthenticatedClient,
    team: UUID | Unset = UNSET,
) -> Error | PbsLibraryItemDetail | None:
    """Load one saved design with its content.

    Args:
        item_id (UUID):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsLibraryItemDetail
    """

    return (
        await asyncio_detailed(
            item_id=item_id,
            client=client,
            team=team,
        )
    ).parsed
