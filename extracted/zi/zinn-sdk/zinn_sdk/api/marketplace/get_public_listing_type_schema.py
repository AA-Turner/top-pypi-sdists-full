from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_public_schema import MarketplacePublicSchema
from ...types import UNSET, Response, Unset


def _get_kwargs(
    key: str,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listing-types/{key}/schema".format(
            key=quote(str(key), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePublicSchema | None:
    if response.status_code == 200:
        response_200 = MarketplacePublicSchema.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePublicSchema]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplacePublicSchema]:
    """The public field schema for a kind of Zinn®.

     ⭐ This is what makes "add a field, no deploy" true on the client side: the vendor form and the
    public renderer are generated from this response rather than compiled against a copy, so a bundle
    pinned to an older build still renders the fields the running engine has.

    ⛔ Public fields only. A private field's label is harmless on its own, but its presence tells a
    scraper exactly which listings to ask about, and this endpoint is anonymous.

    Args:
        key (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePublicSchema]
    """

    kwargs = _get_kwargs(
        key=key,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplacePublicSchema | None:
    """The public field schema for a kind of Zinn®.

     ⭐ This is what makes "add a field, no deploy" true on the client side: the vendor form and the
    public renderer are generated from this response rather than compiled against a copy, so a bundle
    pinned to an older build still renders the fields the running engine has.

    ⛔ Public fields only. A private field's label is harmless on its own, but its presence tells a
    scraper exactly which listings to ask about, and this endpoint is anonymous.

    Args:
        key (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePublicSchema
    """

    return sync_detailed(
        key=key,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplacePublicSchema]:
    """The public field schema for a kind of Zinn®.

     ⭐ This is what makes "add a field, no deploy" true on the client side: the vendor form and the
    public renderer are generated from this response rather than compiled against a copy, so a bundle
    pinned to an older build still renders the fields the running engine has.

    ⛔ Public fields only. A private field's label is harmless on its own, but its presence tells a
    scraper exactly which listings to ask about, and this endpoint is anonymous.

    Args:
        key (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePublicSchema]
    """

    kwargs = _get_kwargs(
        key=key,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplacePublicSchema | None:
    """The public field schema for a kind of Zinn®.

     ⭐ This is what makes "add a field, no deploy" true on the client side: the vendor form and the
    public renderer are generated from this response rather than compiled against a copy, so a bundle
    pinned to an older build still renders the fields the running engine has.

    ⛔ Public fields only. A private field's label is harmless on its own, but its presence tells a
    scraper exactly which listings to ask about, and this endpoint is anonymous.

    Args:
        key (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePublicSchema
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            locale=locale,
        )
    ).parsed
