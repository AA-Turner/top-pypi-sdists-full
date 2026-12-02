from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.billing_currency_change import BillingCurrencyChange
from ...models.billing_currency_change_result import BillingCurrencyChangeResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: BillingCurrencyChange,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/billing-currency".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BillingCurrencyChangeResult | Error | None:
    if response.status_code == 200:
        response_200 = BillingCurrencyChangeResult.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BillingCurrencyChangeResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BillingCurrencyChange,
) -> Response[BillingCurrencyChangeResult | Error]:
    """Change what this organization is invoiced in.

     ⚖️ Owner ruling 2026-08-31 (W37-V). A customer may re-denominate their own organization. Three
    things happen and they are deliberately different:

    1. **Invoices already issued are frozen.** An invoice is a legal document with a number; its
    currency, FX stamps and tax treatment stay as issued, for ever. ⚠️ An invoice that is still DUE
    keeps its old currency and will be collected in it — `invoices_left_in_old_currency` reports how
    many, so the screen can say so rather than let the customer discover it on a bill.

    2. **Live subscriptions re-price from the CATALOGUE**, not by FX-converting the locked price. The
    catalogue's per-currency price is the number a page displayed and the business chose; a converted
    one would be invented and would drift on every rate move. A subscription whose plan has no price in
    the target currency is left in its original currency and counted in `subscriptions_unpriced` — never
    zeroed.

    3. **Wallet credit is converted** at the day's rate, per purse, as a draw-down in the old currency
    plus a grant in the new sharing one reference. Credit is held per `(org, currency)` and currencies
    are never mixed, so leaving it would strand real money the customer could no longer spend.

    ⛔ A dedicated route rather than a field on `PATCH /v1/orgs/{orgId}`: a rename writes one column,
    this moves money. It requires `billing.payment.manage` — the person who may correct a typo in the
    account name is not necessarily the person who may re-denominate the balance. An org you cannot
    reach answers 404, not 403.

    ⭐ Send `dry_run: true` to get exactly these numbers **without** applying anything. The preview runs
    the real conversion inside a transaction it then rolls back, so it cannot disagree with the commit.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingCurrencyChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingCurrencyChangeResult | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BillingCurrencyChange,
) -> BillingCurrencyChangeResult | Error | None:
    """Change what this organization is invoiced in.

     ⚖️ Owner ruling 2026-08-31 (W37-V). A customer may re-denominate their own organization. Three
    things happen and they are deliberately different:

    1. **Invoices already issued are frozen.** An invoice is a legal document with a number; its
    currency, FX stamps and tax treatment stay as issued, for ever. ⚠️ An invoice that is still DUE
    keeps its old currency and will be collected in it — `invoices_left_in_old_currency` reports how
    many, so the screen can say so rather than let the customer discover it on a bill.

    2. **Live subscriptions re-price from the CATALOGUE**, not by FX-converting the locked price. The
    catalogue's per-currency price is the number a page displayed and the business chose; a converted
    one would be invented and would drift on every rate move. A subscription whose plan has no price in
    the target currency is left in its original currency and counted in `subscriptions_unpriced` — never
    zeroed.

    3. **Wallet credit is converted** at the day's rate, per purse, as a draw-down in the old currency
    plus a grant in the new sharing one reference. Credit is held per `(org, currency)` and currencies
    are never mixed, so leaving it would strand real money the customer could no longer spend.

    ⛔ A dedicated route rather than a field on `PATCH /v1/orgs/{orgId}`: a rename writes one column,
    this moves money. It requires `billing.payment.manage` — the person who may correct a typo in the
    account name is not necessarily the person who may re-denominate the balance. An org you cannot
    reach answers 404, not 403.

    ⭐ Send `dry_run: true` to get exactly these numbers **without** applying anything. The preview runs
    the real conversion inside a transaction it then rolls back, so it cannot disagree with the commit.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingCurrencyChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingCurrencyChangeResult | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BillingCurrencyChange,
) -> Response[BillingCurrencyChangeResult | Error]:
    """Change what this organization is invoiced in.

     ⚖️ Owner ruling 2026-08-31 (W37-V). A customer may re-denominate their own organization. Three
    things happen and they are deliberately different:

    1. **Invoices already issued are frozen.** An invoice is a legal document with a number; its
    currency, FX stamps and tax treatment stay as issued, for ever. ⚠️ An invoice that is still DUE
    keeps its old currency and will be collected in it — `invoices_left_in_old_currency` reports how
    many, so the screen can say so rather than let the customer discover it on a bill.

    2. **Live subscriptions re-price from the CATALOGUE**, not by FX-converting the locked price. The
    catalogue's per-currency price is the number a page displayed and the business chose; a converted
    one would be invented and would drift on every rate move. A subscription whose plan has no price in
    the target currency is left in its original currency and counted in `subscriptions_unpriced` — never
    zeroed.

    3. **Wallet credit is converted** at the day's rate, per purse, as a draw-down in the old currency
    plus a grant in the new sharing one reference. Credit is held per `(org, currency)` and currencies
    are never mixed, so leaving it would strand real money the customer could no longer spend.

    ⛔ A dedicated route rather than a field on `PATCH /v1/orgs/{orgId}`: a rename writes one column,
    this moves money. It requires `billing.payment.manage` — the person who may correct a typo in the
    account name is not necessarily the person who may re-denominate the balance. An org you cannot
    reach answers 404, not 403.

    ⭐ Send `dry_run: true` to get exactly these numbers **without** applying anything. The preview runs
    the real conversion inside a transaction it then rolls back, so it cannot disagree with the commit.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingCurrencyChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingCurrencyChangeResult | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BillingCurrencyChange,
) -> BillingCurrencyChangeResult | Error | None:
    """Change what this organization is invoiced in.

     ⚖️ Owner ruling 2026-08-31 (W37-V). A customer may re-denominate their own organization. Three
    things happen and they are deliberately different:

    1. **Invoices already issued are frozen.** An invoice is a legal document with a number; its
    currency, FX stamps and tax treatment stay as issued, for ever. ⚠️ An invoice that is still DUE
    keeps its old currency and will be collected in it — `invoices_left_in_old_currency` reports how
    many, so the screen can say so rather than let the customer discover it on a bill.

    2. **Live subscriptions re-price from the CATALOGUE**, not by FX-converting the locked price. The
    catalogue's per-currency price is the number a page displayed and the business chose; a converted
    one would be invented and would drift on every rate move. A subscription whose plan has no price in
    the target currency is left in its original currency and counted in `subscriptions_unpriced` — never
    zeroed.

    3. **Wallet credit is converted** at the day's rate, per purse, as a draw-down in the old currency
    plus a grant in the new sharing one reference. Credit is held per `(org, currency)` and currencies
    are never mixed, so leaving it would strand real money the customer could no longer spend.

    ⛔ A dedicated route rather than a field on `PATCH /v1/orgs/{orgId}`: a rename writes one column,
    this moves money. It requires `billing.payment.manage` — the person who may correct a typo in the
    account name is not necessarily the person who may re-denominate the balance. An org you cannot
    reach answers 404, not 403.

    ⭐ Send `dry_run: true` to get exactly these numbers **without** applying anything. The preview runs
    the real conversion inside a transaction it then rolls back, so it cannot disagree with the commit.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingCurrencyChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingCurrencyChangeResult | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
