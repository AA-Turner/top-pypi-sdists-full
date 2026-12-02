from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.adhoc_charge import AdhocCharge
from ...models.cancel_adhoc_charge_body import CancelAdhocChargeBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    charge_id: UUID,
    *,
    body: CancelAdhocChargeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/billing/adhoc-charges/{charge_id}/cancel".format(
            charge_id=quote(str(charge_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdhocCharge | Error | None:
    if response.status_code == 200:
        response_200 = AdhocCharge.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdhocCharge | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    charge_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CancelAdhocChargeBody,
) -> Response[AdhocCharge | Error]:
    """Stop an ad-hoc billing item billing again (staff).

     Stops the future and touches nothing already billed. An occurrence that became an order line stays
    exactly as it is: reversing an issued invoice is a credit note, which is a different document with
    its own number.

    The item ends at its paid-through date (the day before its next occurrence), so an add-on it renews
    keeps the days already paid for and not one more; an item that has never billed, or whose occurrence
    is already due, ends now.

    There is deliberately no `DELETE` and no `PUT`. Deleting would destroy the record of a charge a
    customer has already paid; editing the amount of a live recurring item would silently re-price
    something already invoiced, and the invoice and the row would then disagree.

    Args:
        charge_id (UUID):
        body (CancelAdhocChargeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdhocCharge | Error]
    """

    kwargs = _get_kwargs(
        charge_id=charge_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    charge_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CancelAdhocChargeBody,
) -> AdhocCharge | Error | None:
    """Stop an ad-hoc billing item billing again (staff).

     Stops the future and touches nothing already billed. An occurrence that became an order line stays
    exactly as it is: reversing an issued invoice is a credit note, which is a different document with
    its own number.

    The item ends at its paid-through date (the day before its next occurrence), so an add-on it renews
    keeps the days already paid for and not one more; an item that has never billed, or whose occurrence
    is already due, ends now.

    There is deliberately no `DELETE` and no `PUT`. Deleting would destroy the record of a charge a
    customer has already paid; editing the amount of a live recurring item would silently re-price
    something already invoiced, and the invoice and the row would then disagree.

    Args:
        charge_id (UUID):
        body (CancelAdhocChargeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdhocCharge | Error
    """

    return sync_detailed(
        charge_id=charge_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    charge_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CancelAdhocChargeBody,
) -> Response[AdhocCharge | Error]:
    """Stop an ad-hoc billing item billing again (staff).

     Stops the future and touches nothing already billed. An occurrence that became an order line stays
    exactly as it is: reversing an issued invoice is a credit note, which is a different document with
    its own number.

    The item ends at its paid-through date (the day before its next occurrence), so an add-on it renews
    keeps the days already paid for and not one more; an item that has never billed, or whose occurrence
    is already due, ends now.

    There is deliberately no `DELETE` and no `PUT`. Deleting would destroy the record of a charge a
    customer has already paid; editing the amount of a live recurring item would silently re-price
    something already invoiced, and the invoice and the row would then disagree.

    Args:
        charge_id (UUID):
        body (CancelAdhocChargeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdhocCharge | Error]
    """

    kwargs = _get_kwargs(
        charge_id=charge_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    charge_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CancelAdhocChargeBody,
) -> AdhocCharge | Error | None:
    """Stop an ad-hoc billing item billing again (staff).

     Stops the future and touches nothing already billed. An occurrence that became an order line stays
    exactly as it is: reversing an issued invoice is a credit note, which is a different document with
    its own number.

    The item ends at its paid-through date (the day before its next occurrence), so an add-on it renews
    keeps the days already paid for and not one more; an item that has never billed, or whose occurrence
    is already due, ends now.

    There is deliberately no `DELETE` and no `PUT`. Deleting would destroy the record of a charge a
    customer has already paid; editing the amount of a live recurring item would silently re-price
    something already invoiced, and the invoice and the row would then disagree.

    Args:
        charge_id (UUID):
        body (CancelAdhocChargeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdhocCharge | Error
    """

    return (
        await asyncio_detailed(
            charge_id=charge_id,
            client=client,
            body=body,
        )
    ).parsed
