from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.link_placement_page import LinkPlacementPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    *,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/link-targets/{target_id}/placements".format(
            target_id=quote(str(target_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LinkPlacementPage | None:
    if response.status_code == 200:
        response_200 = LinkPlacementPage.from_dict(response.json())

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
) -> Response[Error | LinkPlacementPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | LinkPlacementPage]:
    """Every link to this target, in every post, with its occurrence count.

     The deepest drill-down, and the input the bulk editor will act on.

    ⭐ Each row carries the **whole `<a>` tag**, not just the href and the text. That is deliberate and
    it is what makes *"edit the links in full"* safe: an edit rewrites the href and the text **inside
    the existing tag**, so `rel`, `target` and the theme's classes survive instead of being flattened.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkPlacementPage]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        site_id=site_id,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | LinkPlacementPage | None:
    """Every link to this target, in every post, with its occurrence count.

     The deepest drill-down, and the input the bulk editor will act on.

    ⭐ Each row carries the **whole `<a>` tag**, not just the href and the text. That is deliberate and
    it is what makes *"edit the links in full"* safe: an edit rewrites the href and the text **inside
    the existing tag**, so `rel`, `target` and the theme's classes survive instead of being flattened.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkPlacementPage
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        site_id=site_id,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | LinkPlacementPage]:
    """Every link to this target, in every post, with its occurrence count.

     The deepest drill-down, and the input the bulk editor will act on.

    ⭐ Each row carries the **whole `<a>` tag**, not just the href and the text. That is deliberate and
    it is what makes *"edit the links in full"* safe: an edit rewrites the href and the text **inside
    the existing tag**, so `rel`, `target` and the theme's classes survive instead of being flattened.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkPlacementPage]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        site_id=site_id,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | LinkPlacementPage | None:
    """Every link to this target, in every post, with its occurrence count.

     The deepest drill-down, and the input the bulk editor will act on.

    ⭐ Each row carries the **whole `<a>` tag**, not just the href and the text. That is deliberate and
    it is what makes *"edit the links in full"* safe: an edit rewrites the href and the text **inside
    the existing tag**, so `rel`, `target` and the theme's classes survive instead of being flattened.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkPlacementPage
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            site_id=site_id,
            limit=limit,
            offset=offset,
        )
    ).parsed
