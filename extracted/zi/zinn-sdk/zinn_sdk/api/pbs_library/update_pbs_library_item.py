from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pbs_library_item import PbsLibraryItem
from ...models.pbs_library_item_input import PbsLibraryItemInput
from ...types import UNSET, Response, Unset


def _get_kwargs(
    item_id: UUID,
    *,
    body: PbsLibraryItemInput,
    team: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_team: str | Unset = UNSET
    if not isinstance(team, Unset):
        json_team = str(team)
    params["team"] = json_team

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/pbs-library/items/{item_id}".format(
            item_id=quote(str(item_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PbsLibraryItem | None:
    if response.status_code == 200:
        response_200 = PbsLibraryItem.from_dict(response.json())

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

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
) -> Response[Error | PbsLibraryItem]:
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
    body: PbsLibraryItemInput,
    team: UUID | Unset = UNSET,
) -> Response[Error | PbsLibraryItem]:
    """Rename, re-tag or replace a saved design.

    Args:
        item_id (UUID):
        team (UUID | Unset):
        body (PbsLibraryItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsLibraryItem]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
        body=body,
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
    body: PbsLibraryItemInput,
    team: UUID | Unset = UNSET,
) -> Error | PbsLibraryItem | None:
    """Rename, re-tag or replace a saved design.

    Args:
        item_id (UUID):
        team (UUID | Unset):
        body (PbsLibraryItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsLibraryItem
    """

    return sync_detailed(
        item_id=item_id,
        client=client,
        body=body,
        team=team,
    ).parsed


async def asyncio_detailed(
    item_id: UUID,
    *,
    client: AuthenticatedClient,
    body: PbsLibraryItemInput,
    team: UUID | Unset = UNSET,
) -> Response[Error | PbsLibraryItem]:
    """Rename, re-tag or replace a saved design.

    Args:
        item_id (UUID):
        team (UUID | Unset):
        body (PbsLibraryItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsLibraryItem]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
        body=body,
        team=team,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    item_id: UUID,
    *,
    client: AuthenticatedClient,
    body: PbsLibraryItemInput,
    team: UUID | Unset = UNSET,
) -> Error | PbsLibraryItem | None:
    """Rename, re-tag or replace a saved design.

    Args:
        item_id (UUID):
        team (UUID | Unset):
        body (PbsLibraryItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsLibraryItem
    """

    return (
        await asyncio_detailed(
            item_id=item_id,
            client=client,
            body=body,
            team=team,
        )
    ).parsed
