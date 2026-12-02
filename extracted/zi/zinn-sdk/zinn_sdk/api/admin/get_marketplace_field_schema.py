from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_field_schema_document import MarketplaceFieldSchemaDocument
from ...types import Response


def _get_kwargs(
    listing_type_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/listing-types/{listing_type_id}/field-schema".format(
            listing_type_id=quote(str(listing_type_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceFieldSchemaDocument | None:
    if response.status_code == 200:
        response_200 = MarketplaceFieldSchemaDocument.from_dict(response.json())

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
) -> Response[Error | MarketplaceFieldSchemaDocument]:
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
) -> Response[Error | MarketplaceFieldSchemaDocument]:
    """The fields a listing type declares (staff).

     docs/83 §2. Returns the whole document, the version it is on, and the field kinds this engine knows.

    ⛔ **The kind catalogue is served with the document rather than compiled into the console.** The
    engine and the admin console are two images deployed minutes apart from one commit, so a console
    pinned to an older engine would otherwise offer field types that engine will refuse — and a newer
    console would render a control for a kind the engine cannot store. Shipping the list with the data
    makes the two agree by construction.

    Args:
        listing_type_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceFieldSchemaDocument]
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
) -> Error | MarketplaceFieldSchemaDocument | None:
    """The fields a listing type declares (staff).

     docs/83 §2. Returns the whole document, the version it is on, and the field kinds this engine knows.

    ⛔ **The kind catalogue is served with the document rather than compiled into the console.** The
    engine and the admin console are two images deployed minutes apart from one commit, so a console
    pinned to an older engine would otherwise offer field types that engine will refuse — and a newer
    console would render a control for a kind the engine cannot store. Shipping the list with the data
    makes the two agree by construction.

    Args:
        listing_type_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceFieldSchemaDocument
    """

    return sync_detailed(
        listing_type_id=listing_type_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceFieldSchemaDocument]:
    """The fields a listing type declares (staff).

     docs/83 §2. Returns the whole document, the version it is on, and the field kinds this engine knows.

    ⛔ **The kind catalogue is served with the document rather than compiled into the console.** The
    engine and the admin console are two images deployed minutes apart from one commit, so a console
    pinned to an older engine would otherwise offer field types that engine will refuse — and a newer
    console would render a control for a kind the engine cannot store. Shipping the list with the data
    makes the two agree by construction.

    Args:
        listing_type_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceFieldSchemaDocument]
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
) -> Error | MarketplaceFieldSchemaDocument | None:
    """The fields a listing type declares (staff).

     docs/83 §2. Returns the whole document, the version it is on, and the field kinds this engine knows.

    ⛔ **The kind catalogue is served with the document rather than compiled into the console.** The
    engine and the admin console are two images deployed minutes apart from one commit, so a console
    pinned to an older engine would otherwise offer field types that engine will refuse — and a newer
    console would render a control for a kind the engine cannot store. Shipping the list with the data
    makes the two agree by construction.

    Args:
        listing_type_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceFieldSchemaDocument
    """

    return (
        await asyncio_detailed(
            listing_type_id=listing_type_id,
            client=client,
        )
    ).parsed
