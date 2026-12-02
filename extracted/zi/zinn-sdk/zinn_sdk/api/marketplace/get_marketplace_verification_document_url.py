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
    document_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/vendor/verification/documents/{document_id}/url".format(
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
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceDocumentUrl]:
    """A short-lived URL that downloads one identity document.

     ⛔⛔ **Every view is audit-logged**, including the seller's own view of their own passport. docs/82
    §7a asks *"who looked at this document"*, and the honest answer includes the account holder — a
    support agent investigating an account takeover needs to know the documents were pulled, and from
    which session.

    The URL carries its own signature and is therefore a credential for its lifetime. Never log it,
    never store it.

    Args:
        document_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceDocumentUrl]
    """

    kwargs = _get_kwargs(
        document_id=document_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceDocumentUrl | None:
    """A short-lived URL that downloads one identity document.

     ⛔⛔ **Every view is audit-logged**, including the seller's own view of their own passport. docs/82
    §7a asks *"who looked at this document"*, and the honest answer includes the account holder — a
    support agent investigating an account takeover needs to know the documents were pulled, and from
    which session.

    The URL carries its own signature and is therefore a credential for its lifetime. Never log it,
    never store it.

    Args:
        document_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceDocumentUrl
    """

    return sync_detailed(
        document_id=document_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceDocumentUrl]:
    """A short-lived URL that downloads one identity document.

     ⛔⛔ **Every view is audit-logged**, including the seller's own view of their own passport. docs/82
    §7a asks *"who looked at this document"*, and the honest answer includes the account holder — a
    support agent investigating an account takeover needs to know the documents were pulled, and from
    which session.

    The URL carries its own signature and is therefore a credential for its lifetime. Never log it,
    never store it.

    Args:
        document_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceDocumentUrl]
    """

    kwargs = _get_kwargs(
        document_id=document_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceDocumentUrl | None:
    """A short-lived URL that downloads one identity document.

     ⛔⛔ **Every view is audit-logged**, including the seller's own view of their own passport. docs/82
    §7a asks *"who looked at this document"*, and the honest answer includes the account holder — a
    support agent investigating an account takeover needs to know the documents were pulled, and from
    which session.

    The URL carries its own signature and is therefore a credential for its lifetime. Never log it,
    never store it.

    Args:
        document_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceDocumentUrl
    """

    return (
        await asyncio_detailed(
            document_id=document_id,
            client=client,
        )
    ).parsed
