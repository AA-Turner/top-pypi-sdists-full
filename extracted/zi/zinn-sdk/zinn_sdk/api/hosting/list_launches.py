from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.launch_page import LaunchPage
from ...models.launch_state import LaunchState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    state: LaunchState | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params["cursor"] = cursor

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_app_id: str | Unset = UNSET
    if not isinstance(app_id, Unset):
        json_app_id = str(app_id)
    params["app_id"] = json_app_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/launches",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LaunchPage | None:
    if response.status_code == 200:
        response_200 = LaunchPage.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LaunchPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    state: LaunchState | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> Response[Error | LaunchPage]:
    """The launches of the account.

     Newest first. Needs `sites.view`.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        state (LaunchState | Unset):
        site_id (UUID | Unset):
        app_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LaunchPage]
    """

    kwargs = _get_kwargs(
        limit=limit,
        cursor=cursor,
        state=state,
        site_id=site_id,
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    state: LaunchState | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> Error | LaunchPage | None:
    """The launches of the account.

     Newest first. Needs `sites.view`.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        state (LaunchState | Unset):
        site_id (UUID | Unset):
        app_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LaunchPage
    """

    return sync_detailed(
        client=client,
        limit=limit,
        cursor=cursor,
        state=state,
        site_id=site_id,
        app_id=app_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    state: LaunchState | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> Response[Error | LaunchPage]:
    """The launches of the account.

     Newest first. Needs `sites.view`.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        state (LaunchState | Unset):
        site_id (UUID | Unset):
        app_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LaunchPage]
    """

    kwargs = _get_kwargs(
        limit=limit,
        cursor=cursor,
        state=state,
        site_id=site_id,
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    state: LaunchState | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
) -> Error | LaunchPage | None:
    """The launches of the account.

     Newest first. Needs `sites.view`.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        state (LaunchState | Unset):
        site_id (UUID | Unset):
        app_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LaunchPage
    """

    return (
        await asyncio_detailed(
            client=client,
            limit=limit,
            cursor=cursor,
            state=state,
            site_id=site_id,
            app_id=app_id,
        )
    ).parsed
