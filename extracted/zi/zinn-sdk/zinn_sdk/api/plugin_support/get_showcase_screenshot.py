from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_support_product import PluginSupportProduct
from ...types import Response


def _get_kwargs(
    product: PluginSupportProduct,
    entry_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/plugin-support/showcase/{product}/{entry_id}/screenshot".format(
            product=quote(str(product), safe=""),
            entry_id=quote(str(entry_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    product: PluginSupportProduct,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """An approved entry's screenshot (JPEG).

     Anonymous. `404` for anything not public (pending, removed, no picture yet). The URL in
    `ShowcaseEntryPublic.screenshot_url` carries the capture time (`?v=`), so a new picture is a new
    address and the response is cacheable for an hour.

    Args:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a
            registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        entry_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        product=product,
        entry_id=entry_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    product: PluginSupportProduct,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """An approved entry's screenshot (JPEG).

     Anonymous. `404` for anything not public (pending, removed, no picture yet). The URL in
    `ShowcaseEntryPublic.screenshot_url` carries the capture time (`?v=`), so a new picture is a new
    address and the response is cacheable for an hour.

    Args:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a
            registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        entry_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        product=product,
        entry_id=entry_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    product: PluginSupportProduct,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """An approved entry's screenshot (JPEG).

     Anonymous. `404` for anything not public (pending, removed, no picture yet). The URL in
    `ShowcaseEntryPublic.screenshot_url` carries the capture time (`?v=`), so a new picture is a new
    address and the response is cacheable for an hour.

    Args:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a
            registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        entry_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        product=product,
        entry_id=entry_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    product: PluginSupportProduct,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """An approved entry's screenshot (JPEG).

     Anonymous. `404` for anything not public (pending, removed, no picture yet). The URL in
    `ShowcaseEntryPublic.screenshot_url` carries the capture time (`?v=`), so a new picture is a new
    address and the response is cacheable for an hour.

    Args:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a
            registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        entry_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            product=product,
            entry_id=entry_id,
            client=client,
        )
    ).parsed
