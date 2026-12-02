from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_document_url import MarketplaceDocumentUrl
from ...types import Response


def _get_kwargs(
    verification_id: UUID,
    document_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/verifications/{verification_id}/documents/{document_id}/url".format(
            verification_id=quote(str(verification_id), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceDocumentUrl | None:
    if response.status_code == 200:
        response_200 = MarketplaceDocumentUrl.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceDocumentUrl]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    verification_id: UUID,
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceDocumentUrl]:
    """A short-lived URL that downloads one identity document.

     ⛔⛔ **Its own permission**, not the one that opens the queue. docs/82 §7a asks for a dedicated
    permission separate from ordinary staff admin, and most of a review is done from the metadata — a
    role that opens passports should be a role someone chose to grant.

    ⛔⛔ **Every view is audit-logged**, not every edit. *"Who looked at this document"* is the question
    an auditor asks, and the audit row is written before the URL is returned. The URL carries its own
    signature and is a credential until it expires: never log it, never store it.

    Args:
        verification_id (UUID):
        document_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceDocumentUrl]
    """

    kwargs = _get_kwargs(
        verification_id=verification_id,
        document_id=document_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    verification_id: UUID,
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceDocumentUrl | None:
    """A short-lived URL that downloads one identity document.

     ⛔⛔ **Its own permission**, not the one that opens the queue. docs/82 §7a asks for a dedicated
    permission separate from ordinary staff admin, and most of a review is done from the metadata — a
    role that opens passports should be a role someone chose to grant.

    ⛔⛔ **Every view is audit-logged**, not every edit. *"Who looked at this document"* is the question
    an auditor asks, and the audit row is written before the URL is returned. The URL carries its own
    signature and is a credential until it expires: never log it, never store it.

    Args:
        verification_id (UUID):
        document_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceDocumentUrl
    """

    return sync_detailed(
        verification_id=verification_id,
        document_id=document_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    verification_id: UUID,
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceDocumentUrl]:
    """A short-lived URL that downloads one identity document.

     ⛔⛔ **Its own permission**, not the one that opens the queue. docs/82 §7a asks for a dedicated
    permission separate from ordinary staff admin, and most of a review is done from the metadata — a
    role that opens passports should be a role someone chose to grant.

    ⛔⛔ **Every view is audit-logged**, not every edit. *"Who looked at this document"* is the question
    an auditor asks, and the audit row is written before the URL is returned. The URL carries its own
    signature and is a credential until it expires: never log it, never store it.

    Args:
        verification_id (UUID):
        document_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceDocumentUrl]
    """

    kwargs = _get_kwargs(
        verification_id=verification_id,
        document_id=document_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    verification_id: UUID,
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceDocumentUrl | None:
    """A short-lived URL that downloads one identity document.

     ⛔⛔ **Its own permission**, not the one that opens the queue. docs/82 §7a asks for a dedicated
    permission separate from ordinary staff admin, and most of a review is done from the metadata — a
    role that opens passports should be a role someone chose to grant.

    ⛔⛔ **Every view is audit-logged**, not every edit. *"Who looked at this document"* is the question
    an auditor asks, and the audit row is written before the URL is returned. The URL carries its own
    signature and is a credential until it expires: never log it, never store it.

    Args:
        verification_id (UUID):
        document_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceDocumentUrl
    """

    return (
        await asyncio_detailed(
            verification_id=verification_id,
            document_id=document_id,
            client=client,
        )
    ).parsed
