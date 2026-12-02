from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_field_schema_document import MarketplaceFieldSchemaDocument
from ...models.marketplace_field_schema_update import MarketplaceFieldSchemaUpdate
from ...types import Response


def _get_kwargs(
    listing_type_id: UUID,
    *,
    body: MarketplaceFieldSchemaUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/marketplace/listing-types/{listing_type_id}/field-schema".format(
            listing_type_id=quote(str(listing_type_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    body: MarketplaceFieldSchemaUpdate,
) -> Response[Error | MarketplaceFieldSchemaDocument]:
    """Publish a new version of a listing type's fields (staff).

     The WHOLE document is sent, never one field, and it carries the `schema_version` the editor was
    opened on.

    ⛔ That is the concurrency story rather than a convenience. Per-field CRUD reopens the read-then-
    write race an automated review found on commission rates (defect **D824**), where the test that
    "proved" the guard passed while two concurrent writers could both succeed. A mismatched version is a
    **409**, never a merge: two operators editing one type is the ordinary case here, and silently
    dropping the other's work is the one outcome nobody could detect afterwards.

    ⛔ A document identical to the stored one is **also** a 409. A double-clicked Save would otherwise
    burn a version number and write a history row recording no change, and a history full of no-ops is a
    history nobody reads.

    ⛔ **A field `key` cannot be removed or renamed.** Every listing's stored values are addressed by it,
    and so is every translation of its label — they would not be deleted, they would stop being found.
    Mark the field `deprecated` instead: it disappears from the form and keeps rendering on listings
    that already have it.

    Args:
        listing_type_id (UUID):
        body (MarketplaceFieldSchemaUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceFieldSchemaDocument]
    """

    kwargs = _get_kwargs(
        listing_type_id=listing_type_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceFieldSchemaUpdate,
) -> Error | MarketplaceFieldSchemaDocument | None:
    """Publish a new version of a listing type's fields (staff).

     The WHOLE document is sent, never one field, and it carries the `schema_version` the editor was
    opened on.

    ⛔ That is the concurrency story rather than a convenience. Per-field CRUD reopens the read-then-
    write race an automated review found on commission rates (defect **D824**), where the test that
    "proved" the guard passed while two concurrent writers could both succeed. A mismatched version is a
    **409**, never a merge: two operators editing one type is the ordinary case here, and silently
    dropping the other's work is the one outcome nobody could detect afterwards.

    ⛔ A document identical to the stored one is **also** a 409. A double-clicked Save would otherwise
    burn a version number and write a history row recording no change, and a history full of no-ops is a
    history nobody reads.

    ⛔ **A field `key` cannot be removed or renamed.** Every listing's stored values are addressed by it,
    and so is every translation of its label — they would not be deleted, they would stop being found.
    Mark the field `deprecated` instead: it disappears from the form and keeps rendering on listings
    that already have it.

    Args:
        listing_type_id (UUID):
        body (MarketplaceFieldSchemaUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceFieldSchemaDocument
    """

    return sync_detailed(
        listing_type_id=listing_type_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceFieldSchemaUpdate,
) -> Response[Error | MarketplaceFieldSchemaDocument]:
    """Publish a new version of a listing type's fields (staff).

     The WHOLE document is sent, never one field, and it carries the `schema_version` the editor was
    opened on.

    ⛔ That is the concurrency story rather than a convenience. Per-field CRUD reopens the read-then-
    write race an automated review found on commission rates (defect **D824**), where the test that
    "proved" the guard passed while two concurrent writers could both succeed. A mismatched version is a
    **409**, never a merge: two operators editing one type is the ordinary case here, and silently
    dropping the other's work is the one outcome nobody could detect afterwards.

    ⛔ A document identical to the stored one is **also** a 409. A double-clicked Save would otherwise
    burn a version number and write a history row recording no change, and a history full of no-ops is a
    history nobody reads.

    ⛔ **A field `key` cannot be removed or renamed.** Every listing's stored values are addressed by it,
    and so is every translation of its label — they would not be deleted, they would stop being found.
    Mark the field `deprecated` instead: it disappears from the form and keeps rendering on listings
    that already have it.

    Args:
        listing_type_id (UUID):
        body (MarketplaceFieldSchemaUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceFieldSchemaDocument]
    """

    kwargs = _get_kwargs(
        listing_type_id=listing_type_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceFieldSchemaUpdate,
) -> Error | MarketplaceFieldSchemaDocument | None:
    """Publish a new version of a listing type's fields (staff).

     The WHOLE document is sent, never one field, and it carries the `schema_version` the editor was
    opened on.

    ⛔ That is the concurrency story rather than a convenience. Per-field CRUD reopens the read-then-
    write race an automated review found on commission rates (defect **D824**), where the test that
    "proved" the guard passed while two concurrent writers could both succeed. A mismatched version is a
    **409**, never a merge: two operators editing one type is the ordinary case here, and silently
    dropping the other's work is the one outcome nobody could detect afterwards.

    ⛔ A document identical to the stored one is **also** a 409. A double-clicked Save would otherwise
    burn a version number and write a history row recording no change, and a history full of no-ops is a
    history nobody reads.

    ⛔ **A field `key` cannot be removed or renamed.** Every listing's stored values are addressed by it,
    and so is every translation of its label — they would not be deleted, they would stop being found.
    Mark the field `deprecated` instead: it disappears from the form and keeps rendering on listings
    that already have it.

    Args:
        listing_type_id (UUID):
        body (MarketplaceFieldSchemaUpdate):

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
            body=body,
        )
    ).parsed
