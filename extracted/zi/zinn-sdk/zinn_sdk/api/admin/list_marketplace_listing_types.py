from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing_type_list import MarketplaceListingTypeList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    include_archived: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["include_archived"] = include_archived

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/listing-types",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListingTypeList | None:
    if response.status_code == 200:
        response_200 = MarketplaceListingTypeList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceListingTypeList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = UNSET,
) -> Response[Error | MarketplaceListingTypeList]:
    """The kinds of thing that can be sold (staff).

     docs/78 §4.1 — listing types are **data**, so admin adds one without a deploy. Each carries its VAT
    classification, whether it needs delivery, and how long an undisputed delivery waits before auto-
    acceptance.

    Archived rather than deleted: a type with listings behind it must keep their public URLs alive, and
    a dead URL costs rankings.

    Args:
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingTypeList]
    """

    kwargs = _get_kwargs(
        include_archived=include_archived,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = UNSET,
) -> Error | MarketplaceListingTypeList | None:
    """The kinds of thing that can be sold (staff).

     docs/78 §4.1 — listing types are **data**, so admin adds one without a deploy. Each carries its VAT
    classification, whether it needs delivery, and how long an undisputed delivery waits before auto-
    acceptance.

    Archived rather than deleted: a type with listings behind it must keep their public URLs alive, and
    a dead URL costs rankings.

    Args:
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingTypeList
    """

    return sync_detailed(
        client=client,
        include_archived=include_archived,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = UNSET,
) -> Response[Error | MarketplaceListingTypeList]:
    """The kinds of thing that can be sold (staff).

     docs/78 §4.1 — listing types are **data**, so admin adds one without a deploy. Each carries its VAT
    classification, whether it needs delivery, and how long an undisputed delivery waits before auto-
    acceptance.

    Archived rather than deleted: a type with listings behind it must keep their public URLs alive, and
    a dead URL costs rankings.

    Args:
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingTypeList]
    """

    kwargs = _get_kwargs(
        include_archived=include_archived,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    include_archived: bool | Unset = UNSET,
) -> Error | MarketplaceListingTypeList | None:
    """The kinds of thing that can be sold (staff).

     docs/78 §4.1 — listing types are **data**, so admin adds one without a deploy. Each carries its VAT
    classification, whether it needs delivery, and how long an undisputed delivery waits before auto-
    acceptance.

    Archived rather than deleted: a type with listings behind it must keep their public URLs alive, and
    a dead URL costs rankings.

    Args:
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingTypeList
    """

    return (
        await asyncio_detailed(
            client=client,
            include_archived=include_archived,
        )
    ).parsed
