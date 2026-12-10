from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_domain_order_create import PartnerDomainOrderCreate
from ...models.partner_domain_order_quote import PartnerDomainOrderQuote
from ...models.partner_order import PartnerOrder
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    body: PartnerDomainOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/domain-orders".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerDomainOrderQuote | PartnerOrder | None:
    if response.status_code == 200:
        response_200 = PartnerDomainOrderQuote.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = PartnerOrder.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | PartnerDomainOrderQuote | PartnerOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerDomainOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerDomainOrderQuote | PartnerOrder]:
    """Place a domain order for one of your customers, unpaid.

     Prices every line from our catalogue, re-verifies every availability token and places the order
    `pending_payment`. A line may be a registration or, with `kind: domain_transfer` and the
    `auth_code`, a transfer-in of a name held at another registrar — checked and priced exactly as `POST
    /v1/domains/transfer/preflight` quotes it, and refused with that check's reason when it is not
    eligible. A free transfer-in that a guard on the offer refuses is a `422` whose message is `"<fqdn>:
    <reason>"` and whose `details` carry `{field: "fqdn", code, message}` with code `PREMIUM_NAME` (a
    premium-priced name is never transferred free), `CHECK_FAILED` (try again shortly) or
    `FREE_TRANSFER_LIMIT` (the daily bound on free transfers, per order, per customer and across your
    programme); `NOT_IN_GOOD_STANDING` is returned only when that check is switched on for partner
    orders (off by default). No order is placed. ⛔ Nothing is charged here and no payment method is
    touched: the customer pays on the hosted page named by `pay_url`, and their browser is sent back to
    `return_url` (or `cancel_url`) with only `?order=<human_ref>&status=paid` (or `cancelled`) appended.
    Both URLs must be `https` on a host allowlisted for your programme, matched exactly — anything else
    is a `422` and no order is placed. `pay_url` carries a secret that is stored nowhere and shown only
    in this response; it lives 24 hours. `Idempotency-Key` is **required** — a retry returns the same
    order with a fresh `pay_url` rather than buying the name twice. Requires `partner.domains`.
    **Replays are refund-safe.** A request whose key already placed an order is answered with that order
    (`201`, same `order_id`) BEFORE the body is validated and before any state check, so it is returned
    even if the link, the registrant, the return-URL allowlist or the registrar route changed since;
    `pay_url` is `null` when the link is no longer active or the URLs are no longer allowlisted. Two
    concurrent requests with one key both answer with the one order, or the slower gets `409`
    `in_progress` (retry the SAME request). The key is bound to what was asked for — items (name, kind,
    years, privacy, auto-renew, local presence, held line, registry data), `currency`, `billing_country`
    and `settlement`; NOT the availability token, auth code, exits, `locale` or `dry_run` — and the same
    key with a different body is `409` `idempotency_key_reused` (orders placed before 2026-12-09 replay
    as before). Only a `422` means "not placed"; a `201` or a `409` never means "refund".

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerDomainOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerDomainOrderQuote | PartnerOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerDomainOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerDomainOrderQuote | PartnerOrder | None:
    """Place a domain order for one of your customers, unpaid.

     Prices every line from our catalogue, re-verifies every availability token and places the order
    `pending_payment`. A line may be a registration or, with `kind: domain_transfer` and the
    `auth_code`, a transfer-in of a name held at another registrar — checked and priced exactly as `POST
    /v1/domains/transfer/preflight` quotes it, and refused with that check's reason when it is not
    eligible. A free transfer-in that a guard on the offer refuses is a `422` whose message is `"<fqdn>:
    <reason>"` and whose `details` carry `{field: "fqdn", code, message}` with code `PREMIUM_NAME` (a
    premium-priced name is never transferred free), `CHECK_FAILED` (try again shortly) or
    `FREE_TRANSFER_LIMIT` (the daily bound on free transfers, per order, per customer and across your
    programme); `NOT_IN_GOOD_STANDING` is returned only when that check is switched on for partner
    orders (off by default). No order is placed. ⛔ Nothing is charged here and no payment method is
    touched: the customer pays on the hosted page named by `pay_url`, and their browser is sent back to
    `return_url` (or `cancel_url`) with only `?order=<human_ref>&status=paid` (or `cancelled`) appended.
    Both URLs must be `https` on a host allowlisted for your programme, matched exactly — anything else
    is a `422` and no order is placed. `pay_url` carries a secret that is stored nowhere and shown only
    in this response; it lives 24 hours. `Idempotency-Key` is **required** — a retry returns the same
    order with a fresh `pay_url` rather than buying the name twice. Requires `partner.domains`.
    **Replays are refund-safe.** A request whose key already placed an order is answered with that order
    (`201`, same `order_id`) BEFORE the body is validated and before any state check, so it is returned
    even if the link, the registrant, the return-URL allowlist or the registrar route changed since;
    `pay_url` is `null` when the link is no longer active or the URLs are no longer allowlisted. Two
    concurrent requests with one key both answer with the one order, or the slower gets `409`
    `in_progress` (retry the SAME request). The key is bound to what was asked for — items (name, kind,
    years, privacy, auto-renew, local presence, held line, registry data), `currency`, `billing_country`
    and `settlement`; NOT the availability token, auth code, exits, `locale` or `dry_run` — and the same
    key with a different body is `409` `idempotency_key_reused` (orders placed before 2026-12-09 replay
    as before). Only a `422` means "not placed"; a `201` or a `409` never means "refund".

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerDomainOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerDomainOrderQuote | PartnerOrder
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerDomainOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerDomainOrderQuote | PartnerOrder]:
    """Place a domain order for one of your customers, unpaid.

     Prices every line from our catalogue, re-verifies every availability token and places the order
    `pending_payment`. A line may be a registration or, with `kind: domain_transfer` and the
    `auth_code`, a transfer-in of a name held at another registrar — checked and priced exactly as `POST
    /v1/domains/transfer/preflight` quotes it, and refused with that check's reason when it is not
    eligible. A free transfer-in that a guard on the offer refuses is a `422` whose message is `"<fqdn>:
    <reason>"` and whose `details` carry `{field: "fqdn", code, message}` with code `PREMIUM_NAME` (a
    premium-priced name is never transferred free), `CHECK_FAILED` (try again shortly) or
    `FREE_TRANSFER_LIMIT` (the daily bound on free transfers, per order, per customer and across your
    programme); `NOT_IN_GOOD_STANDING` is returned only when that check is switched on for partner
    orders (off by default). No order is placed. ⛔ Nothing is charged here and no payment method is
    touched: the customer pays on the hosted page named by `pay_url`, and their browser is sent back to
    `return_url` (or `cancel_url`) with only `?order=<human_ref>&status=paid` (or `cancelled`) appended.
    Both URLs must be `https` on a host allowlisted for your programme, matched exactly — anything else
    is a `422` and no order is placed. `pay_url` carries a secret that is stored nowhere and shown only
    in this response; it lives 24 hours. `Idempotency-Key` is **required** — a retry returns the same
    order with a fresh `pay_url` rather than buying the name twice. Requires `partner.domains`.
    **Replays are refund-safe.** A request whose key already placed an order is answered with that order
    (`201`, same `order_id`) BEFORE the body is validated and before any state check, so it is returned
    even if the link, the registrant, the return-URL allowlist or the registrar route changed since;
    `pay_url` is `null` when the link is no longer active or the URLs are no longer allowlisted. Two
    concurrent requests with one key both answer with the one order, or the slower gets `409`
    `in_progress` (retry the SAME request). The key is bound to what was asked for — items (name, kind,
    years, privacy, auto-renew, local presence, held line, registry data), `currency`, `billing_country`
    and `settlement`; NOT the availability token, auth code, exits, `locale` or `dry_run` — and the same
    key with a different body is `409` `idempotency_key_reused` (orders placed before 2026-12-09 replay
    as before). Only a `422` means "not placed"; a `201` or a `409` never means "refund".

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerDomainOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerDomainOrderQuote | PartnerOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerDomainOrderCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerDomainOrderQuote | PartnerOrder | None:
    """Place a domain order for one of your customers, unpaid.

     Prices every line from our catalogue, re-verifies every availability token and places the order
    `pending_payment`. A line may be a registration or, with `kind: domain_transfer` and the
    `auth_code`, a transfer-in of a name held at another registrar — checked and priced exactly as `POST
    /v1/domains/transfer/preflight` quotes it, and refused with that check's reason when it is not
    eligible. A free transfer-in that a guard on the offer refuses is a `422` whose message is `"<fqdn>:
    <reason>"` and whose `details` carry `{field: "fqdn", code, message}` with code `PREMIUM_NAME` (a
    premium-priced name is never transferred free), `CHECK_FAILED` (try again shortly) or
    `FREE_TRANSFER_LIMIT` (the daily bound on free transfers, per order, per customer and across your
    programme); `NOT_IN_GOOD_STANDING` is returned only when that check is switched on for partner
    orders (off by default). No order is placed. ⛔ Nothing is charged here and no payment method is
    touched: the customer pays on the hosted page named by `pay_url`, and their browser is sent back to
    `return_url` (or `cancel_url`) with only `?order=<human_ref>&status=paid` (or `cancelled`) appended.
    Both URLs must be `https` on a host allowlisted for your programme, matched exactly — anything else
    is a `422` and no order is placed. `pay_url` carries a secret that is stored nowhere and shown only
    in this response; it lives 24 hours. `Idempotency-Key` is **required** — a retry returns the same
    order with a fresh `pay_url` rather than buying the name twice. Requires `partner.domains`.
    **Replays are refund-safe.** A request whose key already placed an order is answered with that order
    (`201`, same `order_id`) BEFORE the body is validated and before any state check, so it is returned
    even if the link, the registrant, the return-URL allowlist or the registrar route changed since;
    `pay_url` is `null` when the link is no longer active or the URLs are no longer allowlisted. Two
    concurrent requests with one key both answer with the one order, or the slower gets `409`
    `in_progress` (retry the SAME request). The key is bound to what was asked for — items (name, kind,
    years, privacy, auto-renew, local presence, held line, registry data), `currency`, `billing_country`
    and `settlement`; NOT the availability token, auth code, exits, `locale` or `dry_run` — and the same
    key with a different body is `409` `idempotency_key_reused` (orders placed before 2026-12-09 replay
    as before). Only a `422` means "not placed"; a `201` or a `409` never means "refund".

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerDomainOrderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerDomainOrderQuote | PartnerOrder
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
