from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.extra_purchase import ExtraPurchase
from ...models.extra_purchase_create import ExtraPurchaseCreate
from ...models.purchase_extra_response_202 import PurchaseExtraResponse202
from ...types import UNSET, Response, Unset


def _get_kwargs(
    code: str,
    *,
    body: ExtraPurchaseCreate | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/extras/{code}/purchase".format(
            code=quote(str(code), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExtraPurchase | PurchaseExtraResponse202 | None:
    if response.status_code == 201:
        response_201 = ExtraPurchase.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = PurchaseExtraResponse202.from_dict(response.json())

        return response_202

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
) -> Response[Error | ExtraPurchase | PurchaseExtraResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ExtraPurchaseCreate | Unset = UNSET,
) -> Response[Error | ExtraPurchase | PurchaseExtraResponse202]:
    """Purchase an extra service.

     Buys the extra: it is charged wallet-first then gateway, and handed to durable fulfilment (an
    automated workflow, or a staff task). The price and fulfilment path are server-decided. Requires
    `billing.payment.manage`.

    **AI credit packs on a direct account.** An `ai_credits` pack for an account that buys straight from
    Zinn® (not a reseller's client, not a reseller) is a wallet top-up: `POST /v1/wallet/top-ups` with
    `ai_pack`. Here it is refused with a 422 `refusal.extras.aiPackViaWallet` (`details[0].code`
    `USE_WALLET_TOP_UP`) and nothing is charged. `GET /v1/ai/credits` says which path an account uses
    (`state.buys_via_wallet`).

    **Extra bandwidth.** `extra_bandwidth_100gb`, `extra_bandwidth_300gb` and `extra_bandwidth_1tb` are
    monthly packs for ONE website and need `site_id`. The door refuses, before any charge, with a keyed
    refusal (`refusal.bandwidth.*`: `unknownPack`, `notOnSale`, `noSite`, `notYours`, `onTrial`,
    `notInGoodStanding`, `noBaseLimit`, `unlimited`). A pack adds its transfer to the site's monthly
    bandwidth allowance and lifts a bandwidth quota freeze it is the remedy for; it is listed in `GET
    /v1/extras` only while its launch switch offers it to the caller. **:** a site on our premium
    network buys the premium network packs (`extra_bandwidth_premium_100gb`, `_300gb`, `_1tb`) and every
    other site the three above; the wrong family is refused (`premiumNetworkOnly`,
    `usePremiumNetworkPack`).

    Two different `422`s, and a client must tell them apart: `PAYMENT_METHOD_REQUIRED` means the
    organization holds no chargeable payment method, so nothing was presented to any gateway and nothing
    was refused — the remedy is to add a payment method — or pay with PayPal or cryptocurrency — and buy
    again. `UNPROCESSABLE_ENTITY` on this path is a genuine gateway decline. Reporting the first as the
    second tells a customer who has never entered a card that their bank refused them.

    **Paying in place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.

    **Settling at checkout (CHK-CONTRACT step B).** With `settle: checkout` NOTHING is charged, even
    when a saved card or Zinn® credit could settle it: the purchase is placed exactly as above and the
    response is `202` with the purchase plus `payment` (the `PaymentStep`), so the customer chooses the
    method and the credit in the one checkout panel before money moves. A repeat within 24 hours returns
    the SAME order. A $0 extra is not held and answers `201` as before.

    **WordPress-only add-ons.** AI Update Guard, Site Translation and AccelerateWP run only on
    WordPress. Bought with a `site_id` whose site does not run WordPress (static, PHP, Node.js, any
    other application), the request is refused `422` with the refusal key `refusal.extras.wordpressOnly`
    BEFORE any price is captured or anything is charged. The basket refuses the same line with
    `refusal.cart.extraWordpressOnly` when it is added.
    **Database Maintenance** runs on WordPress and on the Joomla, Drupal, OpenCart, AbanteCart,
    PrestaShop and MediaWiki applications. On a site running any other application both the order step
    (`422`) and the basket refuse it with `refusal.extras.databaseMaintenanceUnsupported`, before
    anything is charged.

    Args:
        code (str):
        body (ExtraPurchaseCreate | Unset): Optional body for purchasing an extra — the price +
            fulfilment path are server-decided.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraPurchase | PurchaseExtraResponse202]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ExtraPurchaseCreate | Unset = UNSET,
) -> Error | ExtraPurchase | PurchaseExtraResponse202 | None:
    """Purchase an extra service.

     Buys the extra: it is charged wallet-first then gateway, and handed to durable fulfilment (an
    automated workflow, or a staff task). The price and fulfilment path are server-decided. Requires
    `billing.payment.manage`.

    **AI credit packs on a direct account.** An `ai_credits` pack for an account that buys straight from
    Zinn® (not a reseller's client, not a reseller) is a wallet top-up: `POST /v1/wallet/top-ups` with
    `ai_pack`. Here it is refused with a 422 `refusal.extras.aiPackViaWallet` (`details[0].code`
    `USE_WALLET_TOP_UP`) and nothing is charged. `GET /v1/ai/credits` says which path an account uses
    (`state.buys_via_wallet`).

    **Extra bandwidth.** `extra_bandwidth_100gb`, `extra_bandwidth_300gb` and `extra_bandwidth_1tb` are
    monthly packs for ONE website and need `site_id`. The door refuses, before any charge, with a keyed
    refusal (`refusal.bandwidth.*`: `unknownPack`, `notOnSale`, `noSite`, `notYours`, `onTrial`,
    `notInGoodStanding`, `noBaseLimit`, `unlimited`). A pack adds its transfer to the site's monthly
    bandwidth allowance and lifts a bandwidth quota freeze it is the remedy for; it is listed in `GET
    /v1/extras` only while its launch switch offers it to the caller. **:** a site on our premium
    network buys the premium network packs (`extra_bandwidth_premium_100gb`, `_300gb`, `_1tb`) and every
    other site the three above; the wrong family is refused (`premiumNetworkOnly`,
    `usePremiumNetworkPack`).

    Two different `422`s, and a client must tell them apart: `PAYMENT_METHOD_REQUIRED` means the
    organization holds no chargeable payment method, so nothing was presented to any gateway and nothing
    was refused — the remedy is to add a payment method — or pay with PayPal or cryptocurrency — and buy
    again. `UNPROCESSABLE_ENTITY` on this path is a genuine gateway decline. Reporting the first as the
    second tells a customer who has never entered a card that their bank refused them.

    **Paying in place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.

    **Settling at checkout (CHK-CONTRACT step B).** With `settle: checkout` NOTHING is charged, even
    when a saved card or Zinn® credit could settle it: the purchase is placed exactly as above and the
    response is `202` with the purchase plus `payment` (the `PaymentStep`), so the customer chooses the
    method and the credit in the one checkout panel before money moves. A repeat within 24 hours returns
    the SAME order. A $0 extra is not held and answers `201` as before.

    **WordPress-only add-ons.** AI Update Guard, Site Translation and AccelerateWP run only on
    WordPress. Bought with a `site_id` whose site does not run WordPress (static, PHP, Node.js, any
    other application), the request is refused `422` with the refusal key `refusal.extras.wordpressOnly`
    BEFORE any price is captured or anything is charged. The basket refuses the same line with
    `refusal.cart.extraWordpressOnly` when it is added.
    **Database Maintenance** runs on WordPress and on the Joomla, Drupal, OpenCart, AbanteCart,
    PrestaShop and MediaWiki applications. On a site running any other application both the order step
    (`422`) and the basket refuse it with `refusal.extras.databaseMaintenanceUnsupported`, before
    anything is charged.

    Args:
        code (str):
        body (ExtraPurchaseCreate | Unset): Optional body for purchasing an extra — the price +
            fulfilment path are server-decided.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraPurchase | PurchaseExtraResponse202
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ExtraPurchaseCreate | Unset = UNSET,
) -> Response[Error | ExtraPurchase | PurchaseExtraResponse202]:
    """Purchase an extra service.

     Buys the extra: it is charged wallet-first then gateway, and handed to durable fulfilment (an
    automated workflow, or a staff task). The price and fulfilment path are server-decided. Requires
    `billing.payment.manage`.

    **AI credit packs on a direct account.** An `ai_credits` pack for an account that buys straight from
    Zinn® (not a reseller's client, not a reseller) is a wallet top-up: `POST /v1/wallet/top-ups` with
    `ai_pack`. Here it is refused with a 422 `refusal.extras.aiPackViaWallet` (`details[0].code`
    `USE_WALLET_TOP_UP`) and nothing is charged. `GET /v1/ai/credits` says which path an account uses
    (`state.buys_via_wallet`).

    **Extra bandwidth.** `extra_bandwidth_100gb`, `extra_bandwidth_300gb` and `extra_bandwidth_1tb` are
    monthly packs for ONE website and need `site_id`. The door refuses, before any charge, with a keyed
    refusal (`refusal.bandwidth.*`: `unknownPack`, `notOnSale`, `noSite`, `notYours`, `onTrial`,
    `notInGoodStanding`, `noBaseLimit`, `unlimited`). A pack adds its transfer to the site's monthly
    bandwidth allowance and lifts a bandwidth quota freeze it is the remedy for; it is listed in `GET
    /v1/extras` only while its launch switch offers it to the caller. **:** a site on our premium
    network buys the premium network packs (`extra_bandwidth_premium_100gb`, `_300gb`, `_1tb`) and every
    other site the three above; the wrong family is refused (`premiumNetworkOnly`,
    `usePremiumNetworkPack`).

    Two different `422`s, and a client must tell them apart: `PAYMENT_METHOD_REQUIRED` means the
    organization holds no chargeable payment method, so nothing was presented to any gateway and nothing
    was refused — the remedy is to add a payment method — or pay with PayPal or cryptocurrency — and buy
    again. `UNPROCESSABLE_ENTITY` on this path is a genuine gateway decline. Reporting the first as the
    second tells a customer who has never entered a card that their bank refused them.

    **Paying in place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.

    **Settling at checkout (CHK-CONTRACT step B).** With `settle: checkout` NOTHING is charged, even
    when a saved card or Zinn® credit could settle it: the purchase is placed exactly as above and the
    response is `202` with the purchase plus `payment` (the `PaymentStep`), so the customer chooses the
    method and the credit in the one checkout panel before money moves. A repeat within 24 hours returns
    the SAME order. A $0 extra is not held and answers `201` as before.

    **WordPress-only add-ons.** AI Update Guard, Site Translation and AccelerateWP run only on
    WordPress. Bought with a `site_id` whose site does not run WordPress (static, PHP, Node.js, any
    other application), the request is refused `422` with the refusal key `refusal.extras.wordpressOnly`
    BEFORE any price is captured or anything is charged. The basket refuses the same line with
    `refusal.cart.extraWordpressOnly` when it is added.
    **Database Maintenance** runs on WordPress and on the Joomla, Drupal, OpenCart, AbanteCart,
    PrestaShop and MediaWiki applications. On a site running any other application both the order step
    (`422`) and the basket refuse it with `refusal.extras.databaseMaintenanceUnsupported`, before
    anything is charged.

    Args:
        code (str):
        body (ExtraPurchaseCreate | Unset): Optional body for purchasing an extra — the price +
            fulfilment path are server-decided.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraPurchase | PurchaseExtraResponse202]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ExtraPurchaseCreate | Unset = UNSET,
) -> Error | ExtraPurchase | PurchaseExtraResponse202 | None:
    """Purchase an extra service.

     Buys the extra: it is charged wallet-first then gateway, and handed to durable fulfilment (an
    automated workflow, or a staff task). The price and fulfilment path are server-decided. Requires
    `billing.payment.manage`.

    **AI credit packs on a direct account.** An `ai_credits` pack for an account that buys straight from
    Zinn® (not a reseller's client, not a reseller) is a wallet top-up: `POST /v1/wallet/top-ups` with
    `ai_pack`. Here it is refused with a 422 `refusal.extras.aiPackViaWallet` (`details[0].code`
    `USE_WALLET_TOP_UP`) and nothing is charged. `GET /v1/ai/credits` says which path an account uses
    (`state.buys_via_wallet`).

    **Extra bandwidth.** `extra_bandwidth_100gb`, `extra_bandwidth_300gb` and `extra_bandwidth_1tb` are
    monthly packs for ONE website and need `site_id`. The door refuses, before any charge, with a keyed
    refusal (`refusal.bandwidth.*`: `unknownPack`, `notOnSale`, `noSite`, `notYours`, `onTrial`,
    `notInGoodStanding`, `noBaseLimit`, `unlimited`). A pack adds its transfer to the site's monthly
    bandwidth allowance and lifts a bandwidth quota freeze it is the remedy for; it is listed in `GET
    /v1/extras` only while its launch switch offers it to the caller. **:** a site on our premium
    network buys the premium network packs (`extra_bandwidth_premium_100gb`, `_300gb`, `_1tb`) and every
    other site the three above; the wrong family is refused (`premiumNetworkOnly`,
    `usePremiumNetworkPack`).

    Two different `422`s, and a client must tell them apart: `PAYMENT_METHOD_REQUIRED` means the
    organization holds no chargeable payment method, so nothing was presented to any gateway and nothing
    was refused — the remedy is to add a payment method — or pay with PayPal or cryptocurrency — and buy
    again. `UNPROCESSABLE_ENTITY` on this path is a genuine gateway decline. Reporting the first as the
    second tells a customer who has never entered a card that their bank refused them.

    **Paying in place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.

    **Settling at checkout (CHK-CONTRACT step B).** With `settle: checkout` NOTHING is charged, even
    when a saved card or Zinn® credit could settle it: the purchase is placed exactly as above and the
    response is `202` with the purchase plus `payment` (the `PaymentStep`), so the customer chooses the
    method and the credit in the one checkout panel before money moves. A repeat within 24 hours returns
    the SAME order. A $0 extra is not held and answers `201` as before.

    **WordPress-only add-ons.** AI Update Guard, Site Translation and AccelerateWP run only on
    WordPress. Bought with a `site_id` whose site does not run WordPress (static, PHP, Node.js, any
    other application), the request is refused `422` with the refusal key `refusal.extras.wordpressOnly`
    BEFORE any price is captured or anything is charged. The basket refuses the same line with
    `refusal.cart.extraWordpressOnly` when it is added.
    **Database Maintenance** runs on WordPress and on the Joomla, Drupal, OpenCart, AbanteCart,
    PrestaShop and MediaWiki applications. On a site running any other application both the order step
    (`422`) and the basket refuse it with `refusal.extras.databaseMaintenanceUnsupported`, before
    anything is charged.

    Args:
        code (str):
        body (ExtraPurchaseCreate | Unset): Optional body for purchasing an extra — the price +
            fulfilment path are server-decided.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraPurchase | PurchaseExtraResponse202
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
