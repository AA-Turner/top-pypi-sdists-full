from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_support_product import PluginSupportProduct
from ...models.showcase_entry_public_list import ShowcaseEntryPublicList
from ...types import Response


def _get_kwargs(
    product: PluginSupportProduct,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/plugin-support/showcase/{product}".format(
            product=quote(str(product), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ShowcaseEntryPublicList | None:
    if response.status_code == 200:
        response_200 = ShowcaseEntryPublicList.from_dict(response.json())

        return response_200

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
) -> Response[Error | ShowcaseEntryPublicList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    product: PluginSupportProduct,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ShowcaseEntryPublicList]:
    """The sites shown on a product website's showcase page.

     Anonymous. ONLY entries a member of staff approved, whose sender consented, and whose screenshot
    exists — newest approval first. Cached for 60 seconds, and the cache is cleared by every approval,
    removal and new screenshot, so a removed site disappears at once. Budget: 600/hour per IP, fail-
    open.

    Args:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a
            registry entry in `engine/pluginsupport/products.py`, not a new endpoint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ShowcaseEntryPublicList]
    """

    kwargs = _get_kwargs(
        product=product,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    product: PluginSupportProduct,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ShowcaseEntryPublicList | None:
    """The sites shown on a product website's showcase page.

     Anonymous. ONLY entries a member of staff approved, whose sender consented, and whose screenshot
    exists — newest approval first. Cached for 60 seconds, and the cache is cleared by every approval,
    removal and new screenshot, so a removed site disappears at once. Budget: 600/hour per IP, fail-
    open.

    Args:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a
            registry entry in `engine/pluginsupport/products.py`, not a new endpoint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ShowcaseEntryPublicList
    """

    return sync_detailed(
        product=product,
        client=client,
    ).parsed


async def asyncio_detailed(
    product: PluginSupportProduct,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ShowcaseEntryPublicList]:
    """The sites shown on a product website's showcase page.

     Anonymous. ONLY entries a member of staff approved, whose sender consented, and whose screenshot
    exists — newest approval first. Cached for 60 seconds, and the cache is cleared by every approval,
    removal and new screenshot, so a removed site disappears at once. Budget: 600/hour per IP, fail-
    open.

    Args:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a
            registry entry in `engine/pluginsupport/products.py`, not a new endpoint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ShowcaseEntryPublicList]
    """

    kwargs = _get_kwargs(
        product=product,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    product: PluginSupportProduct,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ShowcaseEntryPublicList | None:
    """The sites shown on a product website's showcase page.

     Anonymous. ONLY entries a member of staff approved, whose sender consented, and whose screenshot
    exists — newest approval first. Cached for 60 seconds, and the cache is cleared by every approval,
    removal and new screenshot, so a removed site disappears at once. Budget: 600/hour per IP, fail-
    open.

    Args:
        product (PluginSupportProduct): A product plugin support is offered for. Adding one is a
            registry entry in `engine/pluginsupport/products.py`, not a new endpoint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ShowcaseEntryPublicList
    """

    return (
        await asyncio_detailed(
            product=product,
            client=client,
        )
    ).parsed
