from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_purchase import MarketplacePurchase
from ...models.marketplace_revision_request import MarketplaceRevisionRequest
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
    *,
    body: MarketplaceRevisionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/purchases/{sale_id}/revision".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePurchase | None:
    if response.status_code == 200:
        response_200 = MarketplacePurchase.from_dict(response.json())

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
) -> Response[Error | MarketplacePurchase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceRevisionRequest,
) -> Response[Error | MarketplacePurchase]:
    """Send the delivery back, and say what is wrong.

     Requires `billing.payment.manage` in your organisation. Not accepting is a **first-class path**, not
    an error state, and it **pauses the acceptance clock** — so a seller cannot run the timer out by
    stalling, and a buyer who did engage is never auto-accepted for a delivery they rejected.

    The reason is required and becomes part of the order record, visible to the seller: a rejection they
    cannot read is an instruction to change something unnamed, which produces a second rejection.

    Bounded by the package's `revisions_included`, which is a term the buyer paid for rather than an
    unlimited entitlement — exceeding it points at a dispute, which has staff in it. A package promising
    **zero** revisions still allows the first request, because the alternative to it is a chargeback.

    Args:
        sale_id (UUID):
        body (MarketplaceRevisionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePurchase]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceRevisionRequest,
) -> Error | MarketplacePurchase | None:
    """Send the delivery back, and say what is wrong.

     Requires `billing.payment.manage` in your organisation. Not accepting is a **first-class path**, not
    an error state, and it **pauses the acceptance clock** — so a seller cannot run the timer out by
    stalling, and a buyer who did engage is never auto-accepted for a delivery they rejected.

    The reason is required and becomes part of the order record, visible to the seller: a rejection they
    cannot read is an instruction to change something unnamed, which produces a second rejection.

    Bounded by the package's `revisions_included`, which is a term the buyer paid for rather than an
    unlimited entitlement — exceeding it points at a dispute, which has staff in it. A package promising
    **zero** revisions still allows the first request, because the alternative to it is a chargeback.

    Args:
        sale_id (UUID):
        body (MarketplaceRevisionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePurchase
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceRevisionRequest,
) -> Response[Error | MarketplacePurchase]:
    """Send the delivery back, and say what is wrong.

     Requires `billing.payment.manage` in your organisation. Not accepting is a **first-class path**, not
    an error state, and it **pauses the acceptance clock** — so a seller cannot run the timer out by
    stalling, and a buyer who did engage is never auto-accepted for a delivery they rejected.

    The reason is required and becomes part of the order record, visible to the seller: a rejection they
    cannot read is an instruction to change something unnamed, which produces a second rejection.

    Bounded by the package's `revisions_included`, which is a term the buyer paid for rather than an
    unlimited entitlement — exceeding it points at a dispute, which has staff in it. A package promising
    **zero** revisions still allows the first request, because the alternative to it is a chargeback.

    Args:
        sale_id (UUID):
        body (MarketplaceRevisionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePurchase]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceRevisionRequest,
) -> Error | MarketplacePurchase | None:
    """Send the delivery back, and say what is wrong.

     Requires `billing.payment.manage` in your organisation. Not accepting is a **first-class path**, not
    an error state, and it **pauses the acceptance clock** — so a seller cannot run the timer out by
    stalling, and a buyer who did engage is never auto-accepted for a delivery they rejected.

    The reason is required and becomes part of the order record, visible to the seller: a rejection they
    cannot read is an instruction to change something unnamed, which produces a second rejection.

    Bounded by the package's `revisions_included`, which is a term the buyer paid for rather than an
    unlimited entitlement — exceeding it points at a dispute, which has staff in it. A package promising
    **zero** revisions still allows the first request, because the alternative to it is a chargeback.

    Args:
        sale_id (UUID):
        body (MarketplaceRevisionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePurchase
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            body=body,
        )
    ).parsed
