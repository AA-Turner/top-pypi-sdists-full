from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_category import MarketplaceCategory
from ...models.marketplace_category_update import MarketplaceCategoryUpdate
from ...types import Response


def _get_kwargs(
    category_id: UUID,
    *,
    body: MarketplaceCategoryUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/marketplace/categories/{category_id}".format(
            category_id=quote(str(category_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceCategory | None:
    if response.status_code == 200:
        response_200 = MarketplaceCategory.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceCategory]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    category_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceCategoryUpdate,
) -> Response[Error | MarketplaceCategory]:
    """Edit, archive or MOVE a category (staff).

     A move is a parent_id change, and it rewrites the path of the whole subtree in one transaction. The
    path and depth are never set directly by a caller: a stale path does not raise, it just makes a
    public category page list the wrong listings, with a 200 and no log line.

    The key is permanent - it is part of the path and of the public URL in every locale.

    Args:
        category_id (UUID):
        body (MarketplaceCategoryUpdate): Any subset except the key. Sending parent_id MOVES the
            category and rewrites the paths of every descendant.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceCategory]
    """

    kwargs = _get_kwargs(
        category_id=category_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    category_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceCategoryUpdate,
) -> Error | MarketplaceCategory | None:
    """Edit, archive or MOVE a category (staff).

     A move is a parent_id change, and it rewrites the path of the whole subtree in one transaction. The
    path and depth are never set directly by a caller: a stale path does not raise, it just makes a
    public category page list the wrong listings, with a 200 and no log line.

    The key is permanent - it is part of the path and of the public URL in every locale.

    Args:
        category_id (UUID):
        body (MarketplaceCategoryUpdate): Any subset except the key. Sending parent_id MOVES the
            category and rewrites the paths of every descendant.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceCategory
    """

    return sync_detailed(
        category_id=category_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    category_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceCategoryUpdate,
) -> Response[Error | MarketplaceCategory]:
    """Edit, archive or MOVE a category (staff).

     A move is a parent_id change, and it rewrites the path of the whole subtree in one transaction. The
    path and depth are never set directly by a caller: a stale path does not raise, it just makes a
    public category page list the wrong listings, with a 200 and no log line.

    The key is permanent - it is part of the path and of the public URL in every locale.

    Args:
        category_id (UUID):
        body (MarketplaceCategoryUpdate): Any subset except the key. Sending parent_id MOVES the
            category and rewrites the paths of every descendant.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceCategory]
    """

    kwargs = _get_kwargs(
        category_id=category_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    category_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceCategoryUpdate,
) -> Error | MarketplaceCategory | None:
    """Edit, archive or MOVE a category (staff).

     A move is a parent_id change, and it rewrites the path of the whole subtree in one transaction. The
    path and depth are never set directly by a caller: a stale path does not raise, it just makes a
    public category page list the wrong listings, with a 200 and no log line.

    The key is permanent - it is part of the path and of the public URL in every locale.

    Args:
        category_id (UUID):
        body (MarketplaceCategoryUpdate): Any subset except the key. Sending parent_id MOVES the
            category and rewrites the paths of every descendant.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceCategory
    """

    return (
        await asyncio_detailed(
            category_id=category_id,
            client=client,
            body=body,
        )
    ).parsed
