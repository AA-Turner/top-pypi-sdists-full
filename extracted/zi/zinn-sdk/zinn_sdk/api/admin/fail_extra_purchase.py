from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fail_extra_purchase_body import FailExtraPurchaseBody
from ...models.staff_extra_purchase import StaffExtraPurchase
from ...types import Response


def _get_kwargs(
    purchase_id: UUID,
    *,
    body: FailExtraPurchaseBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/extras/queue/{purchase_id}/fail".format(
            purchase_id=quote(str(purchase_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffExtraPurchase | None:
    if response.status_code == 200:
        response_200 = StaffExtraPurchase.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StaffExtraPurchase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FailExtraPurchaseBody,
) -> Response[Error | StaffExtraPurchase]:
    """We cannot deliver it -- give the money back (staff).

     Marks a purchase failed and, by default, **credits the charge back to the customer's wallet**.
    Requires staff + `extras.fulfil` **and** `billing.refund`: working the queue and moving money are
    different levels of trust, and this endpoint does both.

    `reason` is required. A refund with no recorded reason is unauditable.

    `refund: false` is for a purchase already settled another way; the choice is audit-logged either
    way.

    Args:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FailExtraPurchaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffExtraPurchase]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FailExtraPurchaseBody,
) -> Error | StaffExtraPurchase | None:
    """We cannot deliver it -- give the money back (staff).

     Marks a purchase failed and, by default, **credits the charge back to the customer's wallet**.
    Requires staff + `extras.fulfil` **and** `billing.refund`: working the queue and moving money are
    different levels of trust, and this endpoint does both.

    `reason` is required. A refund with no recorded reason is unauditable.

    `refund: false` is for a purchase already settled another way; the choice is audit-logged either
    way.

    Args:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FailExtraPurchaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffExtraPurchase
    """

    return sync_detailed(
        purchase_id=purchase_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FailExtraPurchaseBody,
) -> Response[Error | StaffExtraPurchase]:
    """We cannot deliver it -- give the money back (staff).

     Marks a purchase failed and, by default, **credits the charge back to the customer's wallet**.
    Requires staff + `extras.fulfil` **and** `billing.refund`: working the queue and moving money are
    different levels of trust, and this endpoint does both.

    `reason` is required. A refund with no recorded reason is unauditable.

    `refund: false` is for a purchase already settled another way; the choice is audit-logged either
    way.

    Args:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FailExtraPurchaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffExtraPurchase]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FailExtraPurchaseBody,
) -> Error | StaffExtraPurchase | None:
    """We cannot deliver it -- give the money back (staff).

     Marks a purchase failed and, by default, **credits the charge back to the customer's wallet**.
    Requires staff + `extras.fulfil` **and** `billing.refund`: working the queue and moving money are
    different levels of trust, and this endpoint does both.

    `reason` is required. A refund with no recorded reason is unauditable.

    `refund: false` is for a purchase already settled another way; the choice is audit-logged either
    way.

    Args:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FailExtraPurchaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffExtraPurchase
    """

    return (
        await asyncio_detailed(
            purchase_id=purchase_id,
            client=client,
            body=body,
        )
    ).parsed
