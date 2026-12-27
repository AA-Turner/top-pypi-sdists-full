from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_document_upload import MarketplaceDocumentUpload
from ...models.marketplace_document_upload_request import MarketplaceDocumentUploadRequest
from ...types import Response


def _get_kwargs(
    *,
    body: MarketplaceDocumentUploadRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/verification/documents",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceDocumentUpload | None:
    if response.status_code == 201:
        response_201 = MarketplaceDocumentUpload.from_dict(response.json())

        return response_201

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
) -> Response[Error | MarketplaceDocumentUpload]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceDocumentUploadRequest,
) -> Response[Error | MarketplaceDocumentUpload]:
    """Reserve a document slot and get a short-lived upload URL.

     Requires `marketplace.sell` in the seller's organisation. **The bytes never pass through the
    engine.** The response carries a presigned `PUT` the browser uploads straight to object storage
    with; a 10 MB scan routed through an API worker is 10 MB of a request thread and a request that
    outlives its timeout on a poor connection.

    ⛔ The stored object key is deliberately absent from the response — the seller needs the signed URL,
    never the address of an object in a bucket of identity documents.

    ⛔ **We ask for "a government-issued photo ID"** — passport, national identity card, driving licence
    or residence permit — and there is no country list. A student, workplace or library card is not
    government-issued and is not accepted.

    Args:
        body (MarketplaceDocumentUploadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceDocumentUpload]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceDocumentUploadRequest,
) -> Error | MarketplaceDocumentUpload | None:
    """Reserve a document slot and get a short-lived upload URL.

     Requires `marketplace.sell` in the seller's organisation. **The bytes never pass through the
    engine.** The response carries a presigned `PUT` the browser uploads straight to object storage
    with; a 10 MB scan routed through an API worker is 10 MB of a request thread and a request that
    outlives its timeout on a poor connection.

    ⛔ The stored object key is deliberately absent from the response — the seller needs the signed URL,
    never the address of an object in a bucket of identity documents.

    ⛔ **We ask for "a government-issued photo ID"** — passport, national identity card, driving licence
    or residence permit — and there is no country list. A student, workplace or library card is not
    government-issued and is not accepted.

    Args:
        body (MarketplaceDocumentUploadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceDocumentUpload
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceDocumentUploadRequest,
) -> Response[Error | MarketplaceDocumentUpload]:
    """Reserve a document slot and get a short-lived upload URL.

     Requires `marketplace.sell` in the seller's organisation. **The bytes never pass through the
    engine.** The response carries a presigned `PUT` the browser uploads straight to object storage
    with; a 10 MB scan routed through an API worker is 10 MB of a request thread and a request that
    outlives its timeout on a poor connection.

    ⛔ The stored object key is deliberately absent from the response — the seller needs the signed URL,
    never the address of an object in a bucket of identity documents.

    ⛔ **We ask for "a government-issued photo ID"** — passport, national identity card, driving licence
    or residence permit — and there is no country list. A student, workplace or library card is not
    government-issued and is not accepted.

    Args:
        body (MarketplaceDocumentUploadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceDocumentUpload]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceDocumentUploadRequest,
) -> Error | MarketplaceDocumentUpload | None:
    """Reserve a document slot and get a short-lived upload URL.

     Requires `marketplace.sell` in the seller's organisation. **The bytes never pass through the
    engine.** The response carries a presigned `PUT` the browser uploads straight to object storage
    with; a 10 MB scan routed through an API worker is 10 MB of a request thread and a request that
    outlives its timeout on a poor connection.

    ⛔ The stored object key is deliberately absent from the response — the seller needs the signed URL,
    never the address of an object in a bucket of identity documents.

    ⛔ **We ask for "a government-issued photo ID"** — passport, national identity card, driving licence
    or residence permit — and there is no country list. A student, workplace or library card is not
    government-issued and is not accepted.

    Args:
        body (MarketplaceDocumentUploadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceDocumentUpload
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
