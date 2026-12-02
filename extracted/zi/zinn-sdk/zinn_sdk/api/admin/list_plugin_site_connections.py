from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_plugin_site_connection_page import AdminPluginSiteConnectionPage
from ...models.error import Error
from ...models.list_plugin_site_connections_status import ListPluginSiteConnectionsStatus
from ...models.plugin_support_product import PluginSupportProduct
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    product: PluginSupportProduct | Unset = UNSET,
    status: ListPluginSiteConnectionsStatus | Unset = UNSET,
    email: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_product: str | Unset = UNSET
    if not isinstance(product, Unset):
        json_product = product.value

    params["product"] = json_product

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["email"] = email

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/plugin-support/connections",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPluginSiteConnectionPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminPluginSiteConnectionPage.from_dict(response.json())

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
) -> Response[AdminPluginSiteConnectionPage | Error]:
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
    product: PluginSupportProduct | Unset = UNSET,
    status: ListPluginSiteConnectionsStatus | Unset = UNSET,
    email: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[AdminPluginSiteConnectionPage | Error]:
    """List WordPress sites connected to plugin support.

     Every connected (and revoked) site, newest first. Staff only plus `tickets.view`. Cursor-paginated.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        product (PluginSupportProduct | Unset): A product plugin support is offered for. Adding
            one is a registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        status (ListPluginSiteConnectionsStatus | Unset):
        email (str | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPluginSiteConnectionPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        product=product,
        status=status,
        email=email,
        q=q,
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
    product: PluginSupportProduct | Unset = UNSET,
    status: ListPluginSiteConnectionsStatus | Unset = UNSET,
    email: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> AdminPluginSiteConnectionPage | Error | None:
    """List WordPress sites connected to plugin support.

     Every connected (and revoked) site, newest first. Staff only plus `tickets.view`. Cursor-paginated.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        product (PluginSupportProduct | Unset): A product plugin support is offered for. Adding
            one is a registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        status (ListPluginSiteConnectionsStatus | Unset):
        email (str | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPluginSiteConnectionPage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        product=product,
        status=status,
        email=email,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    product: PluginSupportProduct | Unset = UNSET,
    status: ListPluginSiteConnectionsStatus | Unset = UNSET,
    email: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[AdminPluginSiteConnectionPage | Error]:
    """List WordPress sites connected to plugin support.

     Every connected (and revoked) site, newest first. Staff only plus `tickets.view`. Cursor-paginated.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        product (PluginSupportProduct | Unset): A product plugin support is offered for. Adding
            one is a registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        status (ListPluginSiteConnectionsStatus | Unset):
        email (str | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPluginSiteConnectionPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        product=product,
        status=status,
        email=email,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    product: PluginSupportProduct | Unset = UNSET,
    status: ListPluginSiteConnectionsStatus | Unset = UNSET,
    email: str | Unset = UNSET,
    q: str | Unset = UNSET,
) -> AdminPluginSiteConnectionPage | Error | None:
    """List WordPress sites connected to plugin support.

     Every connected (and revoked) site, newest first. Staff only plus `tickets.view`. Cursor-paginated.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        product (PluginSupportProduct | Unset): A product plugin support is offered for. Adding
            one is a registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        status (ListPluginSiteConnectionsStatus | Unset):
        email (str | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPluginSiteConnectionPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            product=product,
            status=status,
            email=email,
            q=q,
        )
    ).parsed
