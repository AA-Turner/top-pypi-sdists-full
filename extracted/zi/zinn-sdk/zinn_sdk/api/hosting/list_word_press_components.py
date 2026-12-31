from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_word_press_components_kind import ListWordPressComponentsKind
from ...models.word_press_component_count_list import WordPressComponentCountList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    kind: ListWordPressComponentsKind,
    group: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind = kind.value
    params["kind"] = json_kind

    params["group"] = group

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/components",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressComponentCountList | None:
    if response.status_code == 200:
        response_200 = WordPressComponentCountList.from_dict(response.json())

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
) -> Response[Error | WordPressComponentCountList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ListWordPressComponentsKind,
    group: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WordPressComponentCountList]:
    """List every plugin or theme across the caller's WordPress sites.

     One row per plugin or theme name, most used first: on how many sites it is installed, active and
    waiting for an update, and which versions run. Read from the last stored reading of each site, never
    from the sites themselves, so `sites_never_read` and `oldest_read_at` say how much the counts rest
    on. Must-use plugins and drop-ins are left out. Requires `sites.view`.

    Args:
        kind (ListWordPressComponentsKind):
        group (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressComponentCountList]
    """

    kwargs = _get_kwargs(
        kind=kind,
        group=group,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    kind: ListWordPressComponentsKind,
    group: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | WordPressComponentCountList | None:
    """List every plugin or theme across the caller's WordPress sites.

     One row per plugin or theme name, most used first: on how many sites it is installed, active and
    waiting for an update, and which versions run. Read from the last stored reading of each site, never
    from the sites themselves, so `sites_never_read` and `oldest_read_at` say how much the counts rest
    on. Must-use plugins and drop-ins are left out. Requires `sites.view`.

    Args:
        kind (ListWordPressComponentsKind):
        group (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressComponentCountList
    """

    return sync_detailed(
        client=client,
        kind=kind,
        group=group,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ListWordPressComponentsKind,
    group: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WordPressComponentCountList]:
    """List every plugin or theme across the caller's WordPress sites.

     One row per plugin or theme name, most used first: on how many sites it is installed, active and
    waiting for an update, and which versions run. Read from the last stored reading of each site, never
    from the sites themselves, so `sites_never_read` and `oldest_read_at` say how much the counts rest
    on. Must-use plugins and drop-ins are left out. Requires `sites.view`.

    Args:
        kind (ListWordPressComponentsKind):
        group (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressComponentCountList]
    """

    kwargs = _get_kwargs(
        kind=kind,
        group=group,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    kind: ListWordPressComponentsKind,
    group: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | WordPressComponentCountList | None:
    """List every plugin or theme across the caller's WordPress sites.

     One row per plugin or theme name, most used first: on how many sites it is installed, active and
    waiting for an update, and which versions run. Read from the last stored reading of each site, never
    from the sites themselves, so `sites_never_read` and `oldest_read_at` say how much the counts rest
    on. Must-use plugins and drop-ins are left out. Requires `sites.view`.

    Args:
        kind (ListWordPressComponentsKind):
        group (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressComponentCountList
    """

    return (
        await asyncio_detailed(
            client=client,
            kind=kind,
            group=group,
            org_id=org_id,
        )
    ).parsed
