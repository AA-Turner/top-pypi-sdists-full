from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.resolve_marketplace_dispute_body import ResolveMarketplaceDisputeBody
from ...models.resolve_marketplace_dispute_response_200 import ResolveMarketplaceDisputeResponse200
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
    *,
    body: ResolveMarketplaceDisputeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/disputes/{sale_id}/resolve".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResolveMarketplaceDisputeResponse200 | None:
    if response.status_code == 200:
        response_200 = ResolveMarketplaceDisputeResponse200.from_dict(response.json())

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
) -> Response[Error | ResolveMarketplaceDisputeResponse200]:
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
    body: ResolveMarketplaceDisputeBody,
) -> Response[Error | ResolveMarketplaceDisputeResponse200]:
    """Decide a dispute — final and audited (staff, marketplace.manage).

     `release` accepts the order through the ordinary acceptance path and releases the seller's payable;
    an asset transfer's incomplete handover checklist still refuses it (422 `HANDOVER_INCOMPLETE`).
    `refund_manual_required` RECORDS the decision and moves no money: the sale stays `disputed` so the
    payable stays held until a refund is sent by hand. A second decision on the same dispute is refused
    (`DECIDED`). Both parties are notified. s1014 L22 (docs/82 §6): `refund_credit` refunds the buyer to
    account credit in one transaction — the sale becomes `refunded`, the seller's payable is reversed, a
    credit note is issued on the order's invoice and the buyer's org is credited. It is refused with 422
    `REFUND_SWITCH_OFF` while marketplace refunds are switched off (`/v1/admin/marketplace/refund-
    credit`), and it is the one decision allowed after `refund_manual_required` (it carries that
    decision out). Other refusals: `PAYABLE_RELEASED`, `NO_INVOICE`, `ALREADY_CREDITED`,
    `NO_ORDER_LINE`.

    Args:
        sale_id (UUID):
        body (ResolveMarketplaceDisputeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResolveMarketplaceDisputeResponse200]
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
    body: ResolveMarketplaceDisputeBody,
) -> Error | ResolveMarketplaceDisputeResponse200 | None:
    """Decide a dispute — final and audited (staff, marketplace.manage).

     `release` accepts the order through the ordinary acceptance path and releases the seller's payable;
    an asset transfer's incomplete handover checklist still refuses it (422 `HANDOVER_INCOMPLETE`).
    `refund_manual_required` RECORDS the decision and moves no money: the sale stays `disputed` so the
    payable stays held until a refund is sent by hand. A second decision on the same dispute is refused
    (`DECIDED`). Both parties are notified. s1014 L22 (docs/82 §6): `refund_credit` refunds the buyer to
    account credit in one transaction — the sale becomes `refunded`, the seller's payable is reversed, a
    credit note is issued on the order's invoice and the buyer's org is credited. It is refused with 422
    `REFUND_SWITCH_OFF` while marketplace refunds are switched off (`/v1/admin/marketplace/refund-
    credit`), and it is the one decision allowed after `refund_manual_required` (it carries that
    decision out). Other refusals: `PAYABLE_RELEASED`, `NO_INVOICE`, `ALREADY_CREDITED`,
    `NO_ORDER_LINE`.

    Args:
        sale_id (UUID):
        body (ResolveMarketplaceDisputeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResolveMarketplaceDisputeResponse200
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
    body: ResolveMarketplaceDisputeBody,
) -> Response[Error | ResolveMarketplaceDisputeResponse200]:
    """Decide a dispute — final and audited (staff, marketplace.manage).

     `release` accepts the order through the ordinary acceptance path and releases the seller's payable;
    an asset transfer's incomplete handover checklist still refuses it (422 `HANDOVER_INCOMPLETE`).
    `refund_manual_required` RECORDS the decision and moves no money: the sale stays `disputed` so the
    payable stays held until a refund is sent by hand. A second decision on the same dispute is refused
    (`DECIDED`). Both parties are notified. s1014 L22 (docs/82 §6): `refund_credit` refunds the buyer to
    account credit in one transaction — the sale becomes `refunded`, the seller's payable is reversed, a
    credit note is issued on the order's invoice and the buyer's org is credited. It is refused with 422
    `REFUND_SWITCH_OFF` while marketplace refunds are switched off (`/v1/admin/marketplace/refund-
    credit`), and it is the one decision allowed after `refund_manual_required` (it carries that
    decision out). Other refusals: `PAYABLE_RELEASED`, `NO_INVOICE`, `ALREADY_CREDITED`,
    `NO_ORDER_LINE`.

    Args:
        sale_id (UUID):
        body (ResolveMarketplaceDisputeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResolveMarketplaceDisputeResponse200]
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
    body: ResolveMarketplaceDisputeBody,
) -> Error | ResolveMarketplaceDisputeResponse200 | None:
    """Decide a dispute — final and audited (staff, marketplace.manage).

     `release` accepts the order through the ordinary acceptance path and releases the seller's payable;
    an asset transfer's incomplete handover checklist still refuses it (422 `HANDOVER_INCOMPLETE`).
    `refund_manual_required` RECORDS the decision and moves no money: the sale stays `disputed` so the
    payable stays held until a refund is sent by hand. A second decision on the same dispute is refused
    (`DECIDED`). Both parties are notified. s1014 L22 (docs/82 §6): `refund_credit` refunds the buyer to
    account credit in one transaction — the sale becomes `refunded`, the seller's payable is reversed, a
    credit note is issued on the order's invoice and the buyer's org is credited. It is refused with 422
    `REFUND_SWITCH_OFF` while marketplace refunds are switched off (`/v1/admin/marketplace/refund-
    credit`), and it is the one decision allowed after `refund_manual_required` (it carries that
    decision out). Other refusals: `PAYABLE_RELEASED`, `NO_INVOICE`, `ALREADY_CREDITED`,
    `NO_ORDER_LINE`.

    Args:
        sale_id (UUID):
        body (ResolveMarketplaceDisputeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResolveMarketplaceDisputeResponse200
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            body=body,
        )
    ).parsed
