from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_schema_version_list import MarketplaceSchemaVersionList
from ...types import Response


def _get_kwargs(
    listing_type_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/listing-types/{listing_type_id}/schema-versions".format(
            listing_type_id=quote(str(listing_type_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceSchemaVersionList | None:
    if response.status_code == 200:
        response_200 = MarketplaceSchemaVersionList.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceSchemaVersionList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceSchemaVersionList]:
    """Every published version of a listing type's fields (staff).

     Newest first. ⭐ *A history nobody can see is not a history, it is a table.* It matters more here
    than on a price list: a listing renders against the version it was authored under, so "what did v2
    say" is a question an operator has to be able to answer without a database client.

    Args:
        listing_type_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceSchemaVersionList]
    """

    kwargs = _get_kwargs(
        listing_type_id=listing_type_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceSchemaVersionList | None:
    """Every published version of a listing type's fields (staff).

     Newest first. ⭐ *A history nobody can see is not a history, it is a table.* It matters more here
    than on a price list: a listing renders against the version it was authored under, so "what did v2
    say" is a question an operator has to be able to answer without a database client.

    Args:
        listing_type_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceSchemaVersionList
    """

    return sync_detailed(
        listing_type_id=listing_type_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceSchemaVersionList]:
    """Every published version of a listing type's fields (staff).

     Newest first. ⭐ *A history nobody can see is not a history, it is a table.* It matters more here
    than on a price list: a listing renders against the version it was authored under, so "what did v2
    say" is a question an operator has to be able to answer without a database client.

    Args:
        listing_type_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceSchemaVersionList]
    """

    kwargs = _get_kwargs(
        listing_type_id=listing_type_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceSchemaVersionList | None:
    """Every published version of a listing type's fields (staff).

     Newest first. ⭐ *A history nobody can see is not a history, it is a table.* It matters more here
    than on a price list: a listing renders against the version it was authored under, so "what did v2
    say" is a question an operator has to be able to answer without a database client.

    Args:
        listing_type_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceSchemaVersionList
    """

    return (
        await asyncio_detailed(
            listing_type_id=listing_type_id,
            client=client,
        )
    ).parsed
