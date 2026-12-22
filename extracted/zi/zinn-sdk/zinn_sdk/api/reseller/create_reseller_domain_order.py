from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_domain_order import ResellerDomainOrder
from ...models.reseller_domain_order_create import ResellerDomainOrderCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerDomainOrderCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/domain-orders",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerDomainOrder | None:
    if response.status_code == 200:
        response_200 = ResellerDomainOrder.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ResellerDomainOrder.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerDomainOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerDomainOrderCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | ResellerDomainOrder]:
    """Register, transfer in or renew a domain, paid from your Zinn® credit at wholesale.

     What the WHMCS registrar module calls. The order is priced at YOUR wholesale rate (the dated
    reseller domain discount), checked against your spendable Zinn® credit BEFORE anything is charged or
    sent to a registrar, and paid from credit only: a card is never touched. Requires `reseller.manage`
    and an account in good standing.

    ⛔ When credit does not cover the order the answer is `402` with `error_code` `INSUFFICIENT_CREDIT`
    and `details` carrying `needed_minor`, `available_minor`, `currency` and `topup_path`; no registrar
    is called and nothing is charged. `Idempotency-Key` is **required**: a repeat returns the first
    order (`200`, `replayed: true`) and never charges twice. If the registrar later refuses the name,
    the order is HELD and our team alerted; nothing is refunded or cancelled automatically (staff refund
    as Zinn® credit, never to a card). Domains are not otherwise refundable.

    A `register` order re-checks the name live first, before any order exists: taken → `409`
    `DOMAIN_UNAVAILABLE`; the registrar could not say → `503` `AVAILABILITY_UNCONFIRMED` (retry); a
    premium name → `422` `PREMIUM_DOMAIN` (premium names are not sold on this credit-only path). Any
    other checkout refusal is `409` `CHECKOUT_REFUSED` with its own sentence.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ResellerDomainOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerDomainOrder]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerDomainOrderCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | ResellerDomainOrder | None:
    """Register, transfer in or renew a domain, paid from your Zinn® credit at wholesale.

     What the WHMCS registrar module calls. The order is priced at YOUR wholesale rate (the dated
    reseller domain discount), checked against your spendable Zinn® credit BEFORE anything is charged or
    sent to a registrar, and paid from credit only: a card is never touched. Requires `reseller.manage`
    and an account in good standing.

    ⛔ When credit does not cover the order the answer is `402` with `error_code` `INSUFFICIENT_CREDIT`
    and `details` carrying `needed_minor`, `available_minor`, `currency` and `topup_path`; no registrar
    is called and nothing is charged. `Idempotency-Key` is **required**: a repeat returns the first
    order (`200`, `replayed: true`) and never charges twice. If the registrar later refuses the name,
    the order is HELD and our team alerted; nothing is refunded or cancelled automatically (staff refund
    as Zinn® credit, never to a card). Domains are not otherwise refundable.

    A `register` order re-checks the name live first, before any order exists: taken → `409`
    `DOMAIN_UNAVAILABLE`; the registrar could not say → `503` `AVAILABILITY_UNCONFIRMED` (retry); a
    premium name → `422` `PREMIUM_DOMAIN` (premium names are not sold on this credit-only path). Any
    other checkout refusal is `409` `CHECKOUT_REFUSED` with its own sentence.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ResellerDomainOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerDomainOrder
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerDomainOrderCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | ResellerDomainOrder]:
    """Register, transfer in or renew a domain, paid from your Zinn® credit at wholesale.

     What the WHMCS registrar module calls. The order is priced at YOUR wholesale rate (the dated
    reseller domain discount), checked against your spendable Zinn® credit BEFORE anything is charged or
    sent to a registrar, and paid from credit only: a card is never touched. Requires `reseller.manage`
    and an account in good standing.

    ⛔ When credit does not cover the order the answer is `402` with `error_code` `INSUFFICIENT_CREDIT`
    and `details` carrying `needed_minor`, `available_minor`, `currency` and `topup_path`; no registrar
    is called and nothing is charged. `Idempotency-Key` is **required**: a repeat returns the first
    order (`200`, `replayed: true`) and never charges twice. If the registrar later refuses the name,
    the order is HELD and our team alerted; nothing is refunded or cancelled automatically (staff refund
    as Zinn® credit, never to a card). Domains are not otherwise refundable.

    A `register` order re-checks the name live first, before any order exists: taken → `409`
    `DOMAIN_UNAVAILABLE`; the registrar could not say → `503` `AVAILABILITY_UNCONFIRMED` (retry); a
    premium name → `422` `PREMIUM_DOMAIN` (premium names are not sold on this credit-only path). Any
    other checkout refusal is `409` `CHECKOUT_REFUSED` with its own sentence.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ResellerDomainOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerDomainOrder]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerDomainOrderCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | ResellerDomainOrder | None:
    """Register, transfer in or renew a domain, paid from your Zinn® credit at wholesale.

     What the WHMCS registrar module calls. The order is priced at YOUR wholesale rate (the dated
    reseller domain discount), checked against your spendable Zinn® credit BEFORE anything is charged or
    sent to a registrar, and paid from credit only: a card is never touched. Requires `reseller.manage`
    and an account in good standing.

    ⛔ When credit does not cover the order the answer is `402` with `error_code` `INSUFFICIENT_CREDIT`
    and `details` carrying `needed_minor`, `available_minor`, `currency` and `topup_path`; no registrar
    is called and nothing is charged. `Idempotency-Key` is **required**: a repeat returns the first
    order (`200`, `replayed: true`) and never charges twice. If the registrar later refuses the name,
    the order is HELD and our team alerted; nothing is refunded or cancelled automatically (staff refund
    as Zinn® credit, never to a card). Domains are not otherwise refundable.

    A `register` order re-checks the name live first, before any order exists: taken → `409`
    `DOMAIN_UNAVAILABLE`; the registrar could not say → `503` `AVAILABILITY_UNCONFIRMED` (retry); a
    premium name → `422` `PREMIUM_DOMAIN` (premium names are not sold on this credit-only path). Any
    other checkout refusal is `409` `CHECKOUT_REFUSED` with its own sentence.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ResellerDomainOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerDomainOrder
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
            idempotency_key=idempotency_key,
        )
    ).parsed
