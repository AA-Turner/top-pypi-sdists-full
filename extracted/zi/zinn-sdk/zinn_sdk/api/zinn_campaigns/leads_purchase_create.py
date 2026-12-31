from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.lead_purchase import LeadPurchase
from ...models.leads_purchase_create import LeadsPurchaseCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: LeadsPurchaseCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Idempotency-Key"] = str(idempotency_key)

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/leads/purchases",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LeadPurchase | None:
    if response.status_code == 201:
        response_201 = LeadPurchase.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = LeadPurchase.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LeadPurchase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPurchaseCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: str,
) -> Response[Error | LeadPurchase]:
    """Buy targeted leads, paid from the Zinn® wallet in one all-or-nothing debit.

     Gated on `email_marketing.manage` and a verified owner email. `Idempotency-Key` is required: a retry
    with the same key returns the same purchase and never charges twice. `expected_total_minor` must
    equal the total (USD cents, the quantity times the price per lead, rounded up to a whole cent) the
    client showed; a different total answers `422` `refusal.leads.totalChanged` and charges nothing. The
    account must be in good standing for wallet spend (not suspended, no overdue invoice; no
    subscription is needed): otherwise `402` `refusal.leads.notInGoodStanding`. A wallet that cannot
    cover the whole total answers `402` `refusal.leads.walletShort` and nothing is written. Fewer
    matching leads than asked: `409` `refusal.leads.notEnough`. Bought leads are copied into this
    organisation, each with its source and when it was acquired. No lead is contacted. Live Find (`kind:
    livefind`, at most 500 leads, a country required, else `400` `refusal.leads.liveQueryInvalid`): the
    total is priced at the Live Find row and the wallet must cover all of it up front; the answer is
    `202` with a `finding` purchase. A licensed vendor is searched for this order; the purchase turns
    `ready` with only the leads delivered charged (never more than the total shown), or `failed` with an
    `error_kind` and nothing charged. With `own_key_vendor` (a vendor connected under `/v1/leads/find-
    keys`) the search runs on the customer's own key: the total is `0`, nothing is charged to the wallet
    and their vendor credits pay; an unconnected vendor answers `422`
    `refusal.leads.ownKeyNotConnected`. When none of our own suppliers is known to have search credits
    left, Live Find answers `503` `refusal.leads.suppliersEmpty` before anything is written or charged;
    a search on the customer's own key still runs.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (str):
        body (LeadsPurchaseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadPurchase]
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
    body: LeadsPurchaseCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: str,
) -> Error | LeadPurchase | None:
    """Buy targeted leads, paid from the Zinn® wallet in one all-or-nothing debit.

     Gated on `email_marketing.manage` and a verified owner email. `Idempotency-Key` is required: a retry
    with the same key returns the same purchase and never charges twice. `expected_total_minor` must
    equal the total (USD cents, the quantity times the price per lead, rounded up to a whole cent) the
    client showed; a different total answers `422` `refusal.leads.totalChanged` and charges nothing. The
    account must be in good standing for wallet spend (not suspended, no overdue invoice; no
    subscription is needed): otherwise `402` `refusal.leads.notInGoodStanding`. A wallet that cannot
    cover the whole total answers `402` `refusal.leads.walletShort` and nothing is written. Fewer
    matching leads than asked: `409` `refusal.leads.notEnough`. Bought leads are copied into this
    organisation, each with its source and when it was acquired. No lead is contacted. Live Find (`kind:
    livefind`, at most 500 leads, a country required, else `400` `refusal.leads.liveQueryInvalid`): the
    total is priced at the Live Find row and the wallet must cover all of it up front; the answer is
    `202` with a `finding` purchase. A licensed vendor is searched for this order; the purchase turns
    `ready` with only the leads delivered charged (never more than the total shown), or `failed` with an
    `error_kind` and nothing charged. With `own_key_vendor` (a vendor connected under `/v1/leads/find-
    keys`) the search runs on the customer's own key: the total is `0`, nothing is charged to the wallet
    and their vendor credits pay; an unconnected vendor answers `422`
    `refusal.leads.ownKeyNotConnected`. When none of our own suppliers is known to have search credits
    left, Live Find answers `503` `refusal.leads.suppliersEmpty` before anything is written or charged;
    a search on the customer's own key still runs.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (str):
        body (LeadsPurchaseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadPurchase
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
    body: LeadsPurchaseCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: str,
) -> Response[Error | LeadPurchase]:
    """Buy targeted leads, paid from the Zinn® wallet in one all-or-nothing debit.

     Gated on `email_marketing.manage` and a verified owner email. `Idempotency-Key` is required: a retry
    with the same key returns the same purchase and never charges twice. `expected_total_minor` must
    equal the total (USD cents, the quantity times the price per lead, rounded up to a whole cent) the
    client showed; a different total answers `422` `refusal.leads.totalChanged` and charges nothing. The
    account must be in good standing for wallet spend (not suspended, no overdue invoice; no
    subscription is needed): otherwise `402` `refusal.leads.notInGoodStanding`. A wallet that cannot
    cover the whole total answers `402` `refusal.leads.walletShort` and nothing is written. Fewer
    matching leads than asked: `409` `refusal.leads.notEnough`. Bought leads are copied into this
    organisation, each with its source and when it was acquired. No lead is contacted. Live Find (`kind:
    livefind`, at most 500 leads, a country required, else `400` `refusal.leads.liveQueryInvalid`): the
    total is priced at the Live Find row and the wallet must cover all of it up front; the answer is
    `202` with a `finding` purchase. A licensed vendor is searched for this order; the purchase turns
    `ready` with only the leads delivered charged (never more than the total shown), or `failed` with an
    `error_kind` and nothing charged. With `own_key_vendor` (a vendor connected under `/v1/leads/find-
    keys`) the search runs on the customer's own key: the total is `0`, nothing is charged to the wallet
    and their vendor credits pay; an unconnected vendor answers `422`
    `refusal.leads.ownKeyNotConnected`. When none of our own suppliers is known to have search credits
    left, Live Find answers `503` `refusal.leads.suppliersEmpty` before anything is written or charged;
    a search on the customer's own key still runs.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (str):
        body (LeadsPurchaseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadPurchase]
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
    body: LeadsPurchaseCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: str,
) -> Error | LeadPurchase | None:
    """Buy targeted leads, paid from the Zinn® wallet in one all-or-nothing debit.

     Gated on `email_marketing.manage` and a verified owner email. `Idempotency-Key` is required: a retry
    with the same key returns the same purchase and never charges twice. `expected_total_minor` must
    equal the total (USD cents, the quantity times the price per lead, rounded up to a whole cent) the
    client showed; a different total answers `422` `refusal.leads.totalChanged` and charges nothing. The
    account must be in good standing for wallet spend (not suspended, no overdue invoice; no
    subscription is needed): otherwise `402` `refusal.leads.notInGoodStanding`. A wallet that cannot
    cover the whole total answers `402` `refusal.leads.walletShort` and nothing is written. Fewer
    matching leads than asked: `409` `refusal.leads.notEnough`. Bought leads are copied into this
    organisation, each with its source and when it was acquired. No lead is contacted. Live Find (`kind:
    livefind`, at most 500 leads, a country required, else `400` `refusal.leads.liveQueryInvalid`): the
    total is priced at the Live Find row and the wallet must cover all of it up front; the answer is
    `202` with a `finding` purchase. A licensed vendor is searched for this order; the purchase turns
    `ready` with only the leads delivered charged (never more than the total shown), or `failed` with an
    `error_kind` and nothing charged. With `own_key_vendor` (a vendor connected under `/v1/leads/find-
    keys`) the search runs on the customer's own key: the total is `0`, nothing is charged to the wallet
    and their vendor credits pay; an unconnected vendor answers `422`
    `refusal.leads.ownKeyNotConnected`. When none of our own suppliers is known to have search credits
    left, Live Find answers `503` `refusal.leads.suppliersEmpty` before anything is written or charged;
    a search on the customer's own key still runs.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (str):
        body (LeadsPurchaseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadPurchase
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
            idempotency_key=idempotency_key,
        )
    ).parsed
