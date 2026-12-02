from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_pbs_library_items_kind import ListPbsLibraryItemsKind
from ...models.list_pbs_library_items_response_200 import ListPbsLibraryItemsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    kind: ListPbsLibraryItemsKind | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_team: str | Unset = UNSET
    if not isinstance(team, Unset):
        json_team = str(team)
    params["team"] = json_team

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/pbs-library/items",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListPbsLibraryItemsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPbsLibraryItemsResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListPbsLibraryItemsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    kind: ListPbsLibraryItemsKind | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> Response[Error | ListPbsLibraryItemsResponse200]:
    """List saved designs (the private library, or a team's with `team`).

    Args:
        kind (ListPbsLibraryItemsKind | Unset):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPbsLibraryItemsResponse200]
    """

    kwargs = _get_kwargs(
        kind=kind,
        team=team,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    kind: ListPbsLibraryItemsKind | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> Error | ListPbsLibraryItemsResponse200 | None:
    """List saved designs (the private library, or a team's with `team`).

    Args:
        kind (ListPbsLibraryItemsKind | Unset):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPbsLibraryItemsResponse200
    """

    return sync_detailed(
        client=client,
        kind=kind,
        team=team,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    kind: ListPbsLibraryItemsKind | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> Response[Error | ListPbsLibraryItemsResponse200]:
    """List saved designs (the private library, or a team's with `team`).

    Args:
        kind (ListPbsLibraryItemsKind | Unset):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPbsLibraryItemsResponse200]
    """

    kwargs = _get_kwargs(
        kind=kind,
        team=team,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    kind: ListPbsLibraryItemsKind | Unset = UNSET,
    team: UUID | Unset = UNSET,
) -> Error | ListPbsLibraryItemsResponse200 | None:
    """List saved designs (the private library, or a team's with `team`).

    Args:
        kind (ListPbsLibraryItemsKind | Unset):
        team (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPbsLibraryItemsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            kind=kind,
            team=team,
        )
    ).parsed
