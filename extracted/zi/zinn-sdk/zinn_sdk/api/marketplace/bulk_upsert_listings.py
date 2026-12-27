from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_upsert_listings_body import BulkUpsertListingsBody
from ...models.bulk_upsert_listings_response_200 import BulkUpsertListingsResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: BulkUpsertListingsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/bulk",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BulkUpsertListingsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = BulkUpsertListingsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BulkUpsertListingsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkUpsertListingsBody,
) -> Response[BulkUpsertListingsResponse200 | Error]:
    """Create or update up to 200 per-site guest-post listings in one call.

     Requires `marketplace.sell` in the seller's organisation.. Guest posts are listed one per SITE. The
    dashboard parses the seller's CSV (template at `/v1/marketplace/listings/bulk/template.csv`) and
    sends it in batches of at most 200 rows. Each row is created — or UPDATED when this seller already
    lists that site under that type (never duplicated) — and published through the ordinary path
    (measured metrics, content scan, review queue / automatic publish). A bad row is reported with its
    line and reason and never stops the batch. Requires an approved seller account. Translation of each
    live listing's copy starts in a background workflow after the call returns (ANTHSPEND1114), so the
    response never waits on language detection.

    Args:
        body (BulkUpsertListingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkUpsertListingsResponse200 | Error]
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
    body: BulkUpsertListingsBody,
) -> BulkUpsertListingsResponse200 | Error | None:
    """Create or update up to 200 per-site guest-post listings in one call.

     Requires `marketplace.sell` in the seller's organisation.. Guest posts are listed one per SITE. The
    dashboard parses the seller's CSV (template at `/v1/marketplace/listings/bulk/template.csv`) and
    sends it in batches of at most 200 rows. Each row is created — or UPDATED when this seller already
    lists that site under that type (never duplicated) — and published through the ordinary path
    (measured metrics, content scan, review queue / automatic publish). A bad row is reported with its
    line and reason and never stops the batch. Requires an approved seller account. Translation of each
    live listing's copy starts in a background workflow after the call returns (ANTHSPEND1114), so the
    response never waits on language detection.

    Args:
        body (BulkUpsertListingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkUpsertListingsResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkUpsertListingsBody,
) -> Response[BulkUpsertListingsResponse200 | Error]:
    """Create or update up to 200 per-site guest-post listings in one call.

     Requires `marketplace.sell` in the seller's organisation.. Guest posts are listed one per SITE. The
    dashboard parses the seller's CSV (template at `/v1/marketplace/listings/bulk/template.csv`) and
    sends it in batches of at most 200 rows. Each row is created — or UPDATED when this seller already
    lists that site under that type (never duplicated) — and published through the ordinary path
    (measured metrics, content scan, review queue / automatic publish). A bad row is reported with its
    line and reason and never stops the batch. Requires an approved seller account. Translation of each
    live listing's copy starts in a background workflow after the call returns (ANTHSPEND1114), so the
    response never waits on language detection.

    Args:
        body (BulkUpsertListingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkUpsertListingsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BulkUpsertListingsBody,
) -> BulkUpsertListingsResponse200 | Error | None:
    """Create or update up to 200 per-site guest-post listings in one call.

     Requires `marketplace.sell` in the seller's organisation.. Guest posts are listed one per SITE. The
    dashboard parses the seller's CSV (template at `/v1/marketplace/listings/bulk/template.csv`) and
    sends it in batches of at most 200 rows. Each row is created — or UPDATED when this seller already
    lists that site under that type (never duplicated) — and published through the ordinary path
    (measured metrics, content scan, review queue / automatic publish). A bad row is reported with its
    line and reason and never stops the batch. Requires an approved seller account. Translation of each
    live listing's copy starts in a background workflow after the call returns (ANTHSPEND1114), so the
    response never waits on language detection.

    Args:
        body (BulkUpsertListingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkUpsertListingsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
