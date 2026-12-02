from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_marketplace_projects_category import ListMarketplaceProjectsCategory
from ...models.list_marketplace_projects_response_200 import ListMarketplaceProjectsResponse200
from ...models.list_marketplace_projects_scope import ListMarketplaceProjectsScope
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    scope: ListMarketplaceProjectsScope | Unset = ListMarketplaceProjectsScope.MINE,
    category: ListMarketplaceProjectsCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_scope: str | Unset = UNSET
    if not isinstance(scope, Unset):
        json_scope = scope.value

    params["scope"] = json_scope

    json_category: str | Unset = UNSET
    if not isinstance(category, Unset):
        json_category = category.value

    params["category"] = json_category

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/projects",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListMarketplaceProjectsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListMarketplaceProjectsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListMarketplaceProjectsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    scope: ListMarketplaceProjectsScope | Unset = ListMarketplaceProjectsScope.MINE,
    category: ListMarketplaceProjectsCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Response[Error | ListMarketplaceProjectsResponse200]:
    """Your posted projects, or the board of open projects (approved Zinner® sellers).

     `scope=mine` (default): the caller's own orgs' projects with `quote_count`. `scope=board`: every
    OPEN project except the caller's own org's, for an approved Zinner® only, each with `quoted`
    (whether you have already quoted). Briefs are never served anonymously — they are a buyer's own
    words.

    Args:
        scope (ListMarketplaceProjectsScope | Unset):  Default: ListMarketplaceProjectsScope.MINE.
        category (ListMarketplaceProjectsCategory | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceProjectsResponse200]
    """

    kwargs = _get_kwargs(
        scope=scope,
        category=category,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    scope: ListMarketplaceProjectsScope | Unset = ListMarketplaceProjectsScope.MINE,
    category: ListMarketplaceProjectsCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Error | ListMarketplaceProjectsResponse200 | None:
    """Your posted projects, or the board of open projects (approved Zinner® sellers).

     `scope=mine` (default): the caller's own orgs' projects with `quote_count`. `scope=board`: every
    OPEN project except the caller's own org's, for an approved Zinner® only, each with `quoted`
    (whether you have already quoted). Briefs are never served anonymously — they are a buyer's own
    words.

    Args:
        scope (ListMarketplaceProjectsScope | Unset):  Default: ListMarketplaceProjectsScope.MINE.
        category (ListMarketplaceProjectsCategory | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceProjectsResponse200
    """

    return sync_detailed(
        client=client,
        scope=scope,
        category=category,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    scope: ListMarketplaceProjectsScope | Unset = ListMarketplaceProjectsScope.MINE,
    category: ListMarketplaceProjectsCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Response[Error | ListMarketplaceProjectsResponse200]:
    """Your posted projects, or the board of open projects (approved Zinner® sellers).

     `scope=mine` (default): the caller's own orgs' projects with `quote_count`. `scope=board`: every
    OPEN project except the caller's own org's, for an approved Zinner® only, each with `quoted`
    (whether you have already quoted). Briefs are never served anonymously — they are a buyer's own
    words.

    Args:
        scope (ListMarketplaceProjectsScope | Unset):  Default: ListMarketplaceProjectsScope.MINE.
        category (ListMarketplaceProjectsCategory | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceProjectsResponse200]
    """

    kwargs = _get_kwargs(
        scope=scope,
        category=category,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    scope: ListMarketplaceProjectsScope | Unset = ListMarketplaceProjectsScope.MINE,
    category: ListMarketplaceProjectsCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Error | ListMarketplaceProjectsResponse200 | None:
    """Your posted projects, or the board of open projects (approved Zinner® sellers).

     `scope=mine` (default): the caller's own orgs' projects with `quote_count`. `scope=board`: every
    OPEN project except the caller's own org's, for an approved Zinner® only, each with `quoted`
    (whether you have already quoted). Briefs are never served anonymously — they are a buyer's own
    words.

    Args:
        scope (ListMarketplaceProjectsScope | Unset):  Default: ListMarketplaceProjectsScope.MINE.
        category (ListMarketplaceProjectsCategory | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceProjectsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            scope=scope,
            category=category,
            cursor=cursor,
        )
    ).parsed
