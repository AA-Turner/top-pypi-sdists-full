from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_orgs_ordering import ListAdminOrgsOrdering
from ...models.list_admin_orgs_response_200 import ListAdminOrgsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    ordering: ListAdminOrgsOrdering | Unset = ListAdminOrgsOrdering.VALUE_1,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["search"] = search

    json_ordering: str | Unset = UNSET
    if not isinstance(ordering, Unset):
        json_ordering = ordering.value

    params["ordering"] = json_ordering

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/orgs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminOrgsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminOrgsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdminOrgsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    ordering: ListAdminOrgsOrdering | Unset = ListAdminOrgsOrdering.VALUE_1,
) -> Response[Error | ListAdminOrgsResponse200]:
    """Every organization, staff ones included (staff).

     The directory the merge screen picks from. Unlike `GET /v1/admin/customers` this does **not** filter
    to customer org types — the platform's own `staff` org is the commonest merge destination, and a
    directory that hid it would be missing the one entry an operator needs. Requires staff +
    `org.merge`. Cursor-paginated (keyset): follow `page.next_cursor` until `has_more` is false and
    every organization is reachable. It was capped at 500 rows with no cursor until ADMINORGS1114
    (2026-11-14), so an organization past row 500 looked like one that did not exist.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        ordering (ListAdminOrgsOrdering | Unset):  Default: ListAdminOrgsOrdering.VALUE_1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminOrgsResponse200]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        search=search,
        ordering=ordering,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    ordering: ListAdminOrgsOrdering | Unset = ListAdminOrgsOrdering.VALUE_1,
) -> Error | ListAdminOrgsResponse200 | None:
    """Every organization, staff ones included (staff).

     The directory the merge screen picks from. Unlike `GET /v1/admin/customers` this does **not** filter
    to customer org types — the platform's own `staff` org is the commonest merge destination, and a
    directory that hid it would be missing the one entry an operator needs. Requires staff +
    `org.merge`. Cursor-paginated (keyset): follow `page.next_cursor` until `has_more` is false and
    every organization is reachable. It was capped at 500 rows with no cursor until ADMINORGS1114
    (2026-11-14), so an organization past row 500 looked like one that did not exist.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        ordering (ListAdminOrgsOrdering | Unset):  Default: ListAdminOrgsOrdering.VALUE_1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminOrgsResponse200
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        search=search,
        ordering=ordering,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    ordering: ListAdminOrgsOrdering | Unset = ListAdminOrgsOrdering.VALUE_1,
) -> Response[Error | ListAdminOrgsResponse200]:
    """Every organization, staff ones included (staff).

     The directory the merge screen picks from. Unlike `GET /v1/admin/customers` this does **not** filter
    to customer org types — the platform's own `staff` org is the commonest merge destination, and a
    directory that hid it would be missing the one entry an operator needs. Requires staff +
    `org.merge`. Cursor-paginated (keyset): follow `page.next_cursor` until `has_more` is false and
    every organization is reachable. It was capped at 500 rows with no cursor until ADMINORGS1114
    (2026-11-14), so an organization past row 500 looked like one that did not exist.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        ordering (ListAdminOrgsOrdering | Unset):  Default: ListAdminOrgsOrdering.VALUE_1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminOrgsResponse200]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        search=search,
        ordering=ordering,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    ordering: ListAdminOrgsOrdering | Unset = ListAdminOrgsOrdering.VALUE_1,
) -> Error | ListAdminOrgsResponse200 | None:
    """Every organization, staff ones included (staff).

     The directory the merge screen picks from. Unlike `GET /v1/admin/customers` this does **not** filter
    to customer org types — the platform's own `staff` org is the commonest merge destination, and a
    directory that hid it would be missing the one entry an operator needs. Requires staff +
    `org.merge`. Cursor-paginated (keyset): follow `page.next_cursor` until `has_more` is false and
    every organization is reachable. It was capped at 500 rows with no cursor until ADMINORGS1114
    (2026-11-14), so an organization past row 500 looked like one that did not exist.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        ordering (ListAdminOrgsOrdering | Unset):  Default: ListAdminOrgsOrdering.VALUE_1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminOrgsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            search=search,
            ordering=ordering,
        )
    ).parsed
