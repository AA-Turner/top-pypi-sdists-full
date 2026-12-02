from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.adhoc_charge import AdhocCharge
from ...models.adhoc_charge_create import AdhocChargeCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdhocChargeCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/billing/adhoc-charges",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdhocCharge | Error | None:
    if response.status_code == 201:
        response_201 = AdhocCharge.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdhocCharge | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdhocChargeCreate,
) -> Response[AdhocCharge | Error]:
    """Add a billing item to a customer's account (staff).

     Adds one charge — one-off or recurring — to a customer. It is billed by the ordinary money path: co-
    billed onto their next renewal order when one is due that day, on its own order otherwise, taxed by
    the same seam, chased by the same dunning ladder and invoiced by the same sweep as a hosting plan.
    Requires staff + `billing.entitlement.manage`.

    **Money is integer minor units + an ISO currency, and the amount is NET.** Destination VAT is added
    on top per the locked net-constant pricing ruling — £50.00 net becomes £50.00 + £9.50 for a German
    consumer, never £50.00 with the tax carved out of it.

    `taxable: false` does **not** mean "skip tax". It means the supply is outside the scope of VAT,
    captured as that treatment on the invoice line, and it requires `tax_note` saying why.

    `starts_on` may not be earlier than yesterday. Backdating a recurring item would raise every period
    it missed at once; to bill for work already done, add a one-off starting today.

    The action is audit-logged with the amount, the cadence and the reason, so "who charged this
    customer £250 a month" is answerable from the log alone.

    Args:
        body (AdhocChargeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdhocCharge | Error]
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
    body: AdhocChargeCreate,
) -> AdhocCharge | Error | None:
    """Add a billing item to a customer's account (staff).

     Adds one charge — one-off or recurring — to a customer. It is billed by the ordinary money path: co-
    billed onto their next renewal order when one is due that day, on its own order otherwise, taxed by
    the same seam, chased by the same dunning ladder and invoiced by the same sweep as a hosting plan.
    Requires staff + `billing.entitlement.manage`.

    **Money is integer minor units + an ISO currency, and the amount is NET.** Destination VAT is added
    on top per the locked net-constant pricing ruling — £50.00 net becomes £50.00 + £9.50 for a German
    consumer, never £50.00 with the tax carved out of it.

    `taxable: false` does **not** mean "skip tax". It means the supply is outside the scope of VAT,
    captured as that treatment on the invoice line, and it requires `tax_note` saying why.

    `starts_on` may not be earlier than yesterday. Backdating a recurring item would raise every period
    it missed at once; to bill for work already done, add a one-off starting today.

    The action is audit-logged with the amount, the cadence and the reason, so "who charged this
    customer £250 a month" is answerable from the log alone.

    Args:
        body (AdhocChargeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdhocCharge | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdhocChargeCreate,
) -> Response[AdhocCharge | Error]:
    """Add a billing item to a customer's account (staff).

     Adds one charge — one-off or recurring — to a customer. It is billed by the ordinary money path: co-
    billed onto their next renewal order when one is due that day, on its own order otherwise, taxed by
    the same seam, chased by the same dunning ladder and invoiced by the same sweep as a hosting plan.
    Requires staff + `billing.entitlement.manage`.

    **Money is integer minor units + an ISO currency, and the amount is NET.** Destination VAT is added
    on top per the locked net-constant pricing ruling — £50.00 net becomes £50.00 + £9.50 for a German
    consumer, never £50.00 with the tax carved out of it.

    `taxable: false` does **not** mean "skip tax". It means the supply is outside the scope of VAT,
    captured as that treatment on the invoice line, and it requires `tax_note` saying why.

    `starts_on` may not be earlier than yesterday. Backdating a recurring item would raise every period
    it missed at once; to bill for work already done, add a one-off starting today.

    The action is audit-logged with the amount, the cadence and the reason, so "who charged this
    customer £250 a month" is answerable from the log alone.

    Args:
        body (AdhocChargeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdhocCharge | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdhocChargeCreate,
) -> AdhocCharge | Error | None:
    """Add a billing item to a customer's account (staff).

     Adds one charge — one-off or recurring — to a customer. It is billed by the ordinary money path: co-
    billed onto their next renewal order when one is due that day, on its own order otherwise, taxed by
    the same seam, chased by the same dunning ladder and invoiced by the same sweep as a hosting plan.
    Requires staff + `billing.entitlement.manage`.

    **Money is integer minor units + an ISO currency, and the amount is NET.** Destination VAT is added
    on top per the locked net-constant pricing ruling — £50.00 net becomes £50.00 + £9.50 for a German
    consumer, never £50.00 with the tax carved out of it.

    `taxable: false` does **not** mean "skip tax". It means the supply is outside the scope of VAT,
    captured as that treatment on the invoice line, and it requires `tax_note` saying why.

    `starts_on` may not be earlier than yesterday. Backdating a recurring item would raise every period
    it missed at once; to bill for work already done, add a one-off starting today.

    The action is audit-logged with the amount, the cadence and the reason, so "who charged this
    customer £250 a month" is answerable from the log alone.

    Args:
        body (AdhocChargeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdhocCharge | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
