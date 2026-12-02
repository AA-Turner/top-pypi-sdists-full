from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_category_list import MarketplaceCategoryList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    marketplace_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_marketplace_id: str | Unset = UNSET
    if not isinstance(marketplace_id, Unset):
        json_marketplace_id = str(marketplace_id)
    params["marketplace_id"] = json_marketplace_id

    params["include_archived"] = include_archived

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/categories",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceCategoryList | None:
    if response.status_code == 200:
        response_200 = MarketplaceCategoryList.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceCategoryList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    marketplace_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> Response[Error | MarketplaceCategoryList]:
    """One vertical's category tree, flat (staff).

     Served **flat**, with parent_id, path and depth, ordered by path - which is exactly pre-order
    traversal, so a console builds the nesting in one pass. A nested JSON document cannot be paged,
    diffed or partially updated, and every consumer would need its own flattening pass anyway.

    Args:
        marketplace_id (UUID | Unset):
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceCategoryList]
    """

    kwargs = _get_kwargs(
        marketplace_id=marketplace_id,
        include_archived=include_archived,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    marketplace_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> Error | MarketplaceCategoryList | None:
    """One vertical's category tree, flat (staff).

     Served **flat**, with parent_id, path and depth, ordered by path - which is exactly pre-order
    traversal, so a console builds the nesting in one pass. A nested JSON document cannot be paged,
    diffed or partially updated, and every consumer would need its own flattening pass anyway.

    Args:
        marketplace_id (UUID | Unset):
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceCategoryList
    """

    return sync_detailed(
        client=client,
        marketplace_id=marketplace_id,
        include_archived=include_archived,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    marketplace_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> Response[Error | MarketplaceCategoryList]:
    """One vertical's category tree, flat (staff).

     Served **flat**, with parent_id, path and depth, ordered by path - which is exactly pre-order
    traversal, so a console builds the nesting in one pass. A nested JSON document cannot be paged,
    diffed or partially updated, and every consumer would need its own flattening pass anyway.

    Args:
        marketplace_id (UUID | Unset):
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceCategoryList]
    """

    kwargs = _get_kwargs(
        marketplace_id=marketplace_id,
        include_archived=include_archived,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    marketplace_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> Error | MarketplaceCategoryList | None:
    """One vertical's category tree, flat (staff).

     Served **flat**, with parent_id, path and depth, ordered by path - which is exactly pre-order
    traversal, so a console builds the nesting in one pass. A nested JSON document cannot be paged,
    diffed or partially updated, and every consumer would need its own flattening pass anyway.

    Args:
        marketplace_id (UUID | Unset):
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceCategoryList
    """

    return (
        await asyncio_detailed(
            client=client,
            marketplace_id=marketplace_id,
            include_archived=include_archived,
        )
    ).parsed
