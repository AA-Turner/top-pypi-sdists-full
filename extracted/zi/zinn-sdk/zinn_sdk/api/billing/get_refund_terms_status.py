from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.refund_terms_status import RefundTermsStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    order_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_order_id: str | Unset = UNSET
    if not isinstance(order_id, Unset):
        json_order_id = str(order_id)
    params["order_id"] = json_order_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/billing/refund-terms",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RefundTermsStatus | None:
    if response.status_code == 200:
        response_200 = RefundTermsStatus.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RefundTermsStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    order_id: UUID | Unset = UNSET,
) -> Response[Error | RefundTermsStatus]:
    """Whether the organization agreed that refunds are issued as Zinn® credit.

     `accepted` is `true` when there is nothing to ask: the organization agreed to the refund wording in
    force (`version`), its account is never asked, or `order_id` names a bill it already owes (a
    renewal, metered use). While it is `false`, a checkout without `accept_refund_terms: true` is
    refused `422 REFUND_TERMS_REQUIRED` before anything is placed or charged, and so is any other
    payment request that sends `accept_refund_terms: false`. A payment screen reads this first and asks
    for the tick beside the pay button. Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        order_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefundTermsStatus]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        order_id=order_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    order_id: UUID | Unset = UNSET,
) -> Error | RefundTermsStatus | None:
    """Whether the organization agreed that refunds are issued as Zinn® credit.

     `accepted` is `true` when there is nothing to ask: the organization agreed to the refund wording in
    force (`version`), its account is never asked, or `order_id` names a bill it already owes (a
    renewal, metered use). While it is `false`, a checkout without `accept_refund_terms: true` is
    refused `422 REFUND_TERMS_REQUIRED` before anything is placed or charged, and so is any other
    payment request that sends `accept_refund_terms: false`. A payment screen reads this first and asks
    for the tick beside the pay button. Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        order_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefundTermsStatus
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        order_id=order_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    order_id: UUID | Unset = UNSET,
) -> Response[Error | RefundTermsStatus]:
    """Whether the organization agreed that refunds are issued as Zinn® credit.

     `accepted` is `true` when there is nothing to ask: the organization agreed to the refund wording in
    force (`version`), its account is never asked, or `order_id` names a bill it already owes (a
    renewal, metered use). While it is `false`, a checkout without `accept_refund_terms: true` is
    refused `422 REFUND_TERMS_REQUIRED` before anything is placed or charged, and so is any other
    payment request that sends `accept_refund_terms: false`. A payment screen reads this first and asks
    for the tick beside the pay button. Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        order_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefundTermsStatus]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        order_id=order_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    order_id: UUID | Unset = UNSET,
) -> Error | RefundTermsStatus | None:
    """Whether the organization agreed that refunds are issued as Zinn® credit.

     `accepted` is `true` when there is nothing to ask: the organization agreed to the refund wording in
    force (`version`), its account is never asked, or `order_id` names a bill it already owes (a
    renewal, metered use). While it is `false`, a checkout without `accept_refund_terms: true` is
    refused `422 REFUND_TERMS_REQUIRED` before anything is placed or charged, and so is any other
    payment request that sends `accept_refund_terms: false`. A payment screen reads this first and asks
    for the tick beside the pay button. Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        order_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefundTermsStatus
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            order_id=order_id,
        )
    ).parsed
