from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_php_catalogue_sort import ListPhpCatalogueSort
from ...models.php_catalogue_list import PhpCatalogueList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    sort: ListPhpCatalogueSort | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/php-catalogue",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PhpCatalogueList | None:
    if response.status_code == 200:
        response_200 = PhpCatalogueList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PhpCatalogueList]:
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
    sort: ListPhpCatalogueSort | Unset = UNSET,
) -> Response[Error | PhpCatalogueList]:
    """The PHP shelf, the fleet under it, and every change to it (staff).

     Three facts per PHP family that go wrong together and are therefore on one screen: the tier we SELL
    (`status`), how many boxes actually have it installed (`installed_hosts`), and how long upstream
    still patches it (`upstream_eol`). Plus the append-only history of every tier move and default
    promotion, with the upstream date the decision rested on — `PhpVersion` overwrites its own status,
    so before this existed "when did 8.3 stop being active, and why" had no answer anywhere.
    `installed_hosts` is **null** when no box has reported its PHP roots at all, never 0: "we cannot
    see" and "it is not there" are different facts. `upstream_eol` null means we have not read upstream
    for that family, not that it is supported for ever. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        sort (ListPhpCatalogueSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PhpCatalogueList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        sort=sort,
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
    sort: ListPhpCatalogueSort | Unset = UNSET,
) -> Error | PhpCatalogueList | None:
    """The PHP shelf, the fleet under it, and every change to it (staff).

     Three facts per PHP family that go wrong together and are therefore on one screen: the tier we SELL
    (`status`), how many boxes actually have it installed (`installed_hosts`), and how long upstream
    still patches it (`upstream_eol`). Plus the append-only history of every tier move and default
    promotion, with the upstream date the decision rested on — `PhpVersion` overwrites its own status,
    so before this existed "when did 8.3 stop being active, and why" had no answer anywhere.
    `installed_hosts` is **null** when no box has reported its PHP roots at all, never 0: "we cannot
    see" and "it is not there" are different facts. `upstream_eol` null means we have not read upstream
    for that family, not that it is supported for ever. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        sort (ListPhpCatalogueSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PhpCatalogueList
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        sort=sort,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    sort: ListPhpCatalogueSort | Unset = UNSET,
) -> Response[Error | PhpCatalogueList]:
    """The PHP shelf, the fleet under it, and every change to it (staff).

     Three facts per PHP family that go wrong together and are therefore on one screen: the tier we SELL
    (`status`), how many boxes actually have it installed (`installed_hosts`), and how long upstream
    still patches it (`upstream_eol`). Plus the append-only history of every tier move and default
    promotion, with the upstream date the decision rested on — `PhpVersion` overwrites its own status,
    so before this existed "when did 8.3 stop being active, and why" had no answer anywhere.
    `installed_hosts` is **null** when no box has reported its PHP roots at all, never 0: "we cannot
    see" and "it is not there" are different facts. `upstream_eol` null means we have not read upstream
    for that family, not that it is supported for ever. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        sort (ListPhpCatalogueSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PhpCatalogueList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        sort=sort,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    sort: ListPhpCatalogueSort | Unset = UNSET,
) -> Error | PhpCatalogueList | None:
    """The PHP shelf, the fleet under it, and every change to it (staff).

     Three facts per PHP family that go wrong together and are therefore on one screen: the tier we SELL
    (`status`), how many boxes actually have it installed (`installed_hosts`), and how long upstream
    still patches it (`upstream_eol`). Plus the append-only history of every tier move and default
    promotion, with the upstream date the decision rested on — `PhpVersion` overwrites its own status,
    so before this existed "when did 8.3 stop being active, and why" had no answer anywhere.
    `installed_hosts` is **null** when no box has reported its PHP roots at all, never 0: "we cannot
    see" and "it is not there" are different facts. `upstream_eol` null means we have not read upstream
    for that family, not that it is supported for ever. Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        sort (ListPhpCatalogueSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PhpCatalogueList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            sort=sort,
        )
    ).parsed
