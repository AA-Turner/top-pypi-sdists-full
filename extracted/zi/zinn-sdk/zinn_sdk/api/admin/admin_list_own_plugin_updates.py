from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.own_plugin_update_page import OwnPluginUpdatePage
from ...models.own_plugin_update_state import OwnPluginUpdateState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    site_id: UUID | Unset = UNSET,
    state: OwnPluginUpdateState | Unset = UNSET,
    slug: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["slug"] = slug

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/plugin-updates",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OwnPluginUpdatePage | None:
    if response.status_code == 200:
        response_200 = OwnPluginUpdatePage.from_dict(response.json())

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
) -> Response[Error | OwnPluginUpdatePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    state: OwnPluginUpdateState | Unset = UNSET,
    slug: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | OwnPluginUpdatePage]:
    """Checked updates of our own plugins, newest first (staff).

     Every checked automatic update of a Zinn® plugin on a hosted WordPress site: what was installed,
    what the before/after check found, and whether it was rolled back. Requires staff
    `wpplugins.publish`.

    Args:
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (OwnPluginUpdateState | Unset):
        slug (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginUpdatePage]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        state=state,
        slug=slug,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    state: OwnPluginUpdateState | Unset = UNSET,
    slug: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | OwnPluginUpdatePage | None:
    """Checked updates of our own plugins, newest first (staff).

     Every checked automatic update of a Zinn® plugin on a hosted WordPress site: what was installed,
    what the before/after check found, and whether it was rolled back. Requires staff
    `wpplugins.publish`.

    Args:
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (OwnPluginUpdateState | Unset):
        slug (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginUpdatePage
    """

    return sync_detailed(
        client=client,
        site_id=site_id,
        state=state,
        slug=slug,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    state: OwnPluginUpdateState | Unset = UNSET,
    slug: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | OwnPluginUpdatePage]:
    """Checked updates of our own plugins, newest first (staff).

     Every checked automatic update of a Zinn® plugin on a hosted WordPress site: what was installed,
    what the before/after check found, and whether it was rolled back. Requires staff
    `wpplugins.publish`.

    Args:
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (OwnPluginUpdateState | Unset):
        slug (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginUpdatePage]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        state=state,
        slug=slug,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    state: OwnPluginUpdateState | Unset = UNSET,
    slug: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | OwnPluginUpdatePage | None:
    """Checked updates of our own plugins, newest first (staff).

     Every checked automatic update of a Zinn® plugin on a hosted WordPress site: what was installed,
    what the before/after check found, and whether it was rolled back. Requires staff
    `wpplugins.publish`.

    Args:
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (OwnPluginUpdateState | Unset):
        slug (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginUpdatePage
    """

    return (
        await asyncio_detailed(
            client=client,
            site_id=site_id,
            state=state,
            slug=slug,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
