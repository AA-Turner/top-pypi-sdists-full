from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.link_edit_preview import LinkEditPreview
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    *,
    site_id: list[UUID] | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_site_id: list[str] | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = []
        for site_id_item_data in site_id:
            site_id_item = str(site_id_item_data)
            json_site_id.append(site_id_item)

    params["site_id"] = json_site_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/link-targets/{target_id}/edit-preview".format(
            target_id=quote(str(target_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LinkEditPreview | None:
    if response.status_code == 200:
        response_200 = LinkEditPreview.from_dict(response.json())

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
) -> Response[Error | LinkEditPreview]:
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
    site_id: list[UUID] | Unset = UNSET,
) -> Response[Error | LinkEditPreview]:
    """How many links, posts and sites a bulk edit would change.

     The confirmation's own numbers, following whatever site selection the operator has made. Gated on
    `links.view`: counting what would change is reading, not writing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (list[UUID] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkEditPreview]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    site_id: list[UUID] | Unset = UNSET,
) -> Error | LinkEditPreview | None:
    """How many links, posts and sites a bulk edit would change.

     The confirmation's own numbers, following whatever site selection the operator has made. Gated on
    `links.view`: counting what would change is reading, not writing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (list[UUID] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkEditPreview
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        site_id=site_id,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    site_id: list[UUID] | Unset = UNSET,
) -> Response[Error | LinkEditPreview]:
    """How many links, posts and sites a bulk edit would change.

     The confirmation's own numbers, following whatever site selection the operator has made. Gated on
    `links.view`: counting what would change is reading, not writing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (list[UUID] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkEditPreview]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    site_id: list[UUID] | Unset = UNSET,
) -> Error | LinkEditPreview | None:
    """How many links, posts and sites a bulk edit would change.

     The confirmation's own numbers, following whatever site selection the operator has made. Gated on
    `links.view`: counting what would change is reading, not writing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (list[UUID] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkEditPreview
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            site_id=site_id,
        )
    ).parsed
