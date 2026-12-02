from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_certificate_order import AdminCertificateOrder
from ...models.error import Error
from ...models.release_admin_certificate_order_body import ReleaseAdminCertificateOrderBody
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    *,
    body: ReleaseAdminCertificateOrderBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/certificate-orders/{order_id}/release".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCertificateOrder | Error | None:
    if response.status_code == 200:
        response_200 = AdminCertificateOrder.from_dict(response.json())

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
) -> Response[AdminCertificateOrder | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReleaseAdminCertificateOrderBody,
) -> Response[AdminCertificateOrder | Error]:
    """Release ONE held certificate order (staff).

     ⚖️ A paid certificate the authority did not confirm (or whose account lapsed before it was bought)
    is `held`, never refunded or cancelled automatically. Staff settle it here. `attach` records the
    authority's order reference (the authority DOES hold the order; `vendor_ref` required) and moves it
    to `awaiting_validation`; `reopen` clears the claim and returns the order to `pending`, so the
    customer's paid order can be submitted once more (staff confirmed the authority holds none). ⛔ Moves
    no money: a refund stays the admin order refund, as Zinn® credit. Acts in the row's own org scope
    and is audit-logged (`certificates.held_order.released`). `409` when the order is not held, `422`
    for a bad body. Requires staff + `billing.refund`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReleaseAdminCertificateOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCertificateOrder | Error]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReleaseAdminCertificateOrderBody,
) -> AdminCertificateOrder | Error | None:
    """Release ONE held certificate order (staff).

     ⚖️ A paid certificate the authority did not confirm (or whose account lapsed before it was bought)
    is `held`, never refunded or cancelled automatically. Staff settle it here. `attach` records the
    authority's order reference (the authority DOES hold the order; `vendor_ref` required) and moves it
    to `awaiting_validation`; `reopen` clears the claim and returns the order to `pending`, so the
    customer's paid order can be submitted once more (staff confirmed the authority holds none). ⛔ Moves
    no money: a refund stays the admin order refund, as Zinn® credit. Acts in the row's own org scope
    and is audit-logged (`certificates.held_order.released`). `409` when the order is not held, `422`
    for a bad body. Requires staff + `billing.refund`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReleaseAdminCertificateOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCertificateOrder | Error
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReleaseAdminCertificateOrderBody,
) -> Response[AdminCertificateOrder | Error]:
    """Release ONE held certificate order (staff).

     ⚖️ A paid certificate the authority did not confirm (or whose account lapsed before it was bought)
    is `held`, never refunded or cancelled automatically. Staff settle it here. `attach` records the
    authority's order reference (the authority DOES hold the order; `vendor_ref` required) and moves it
    to `awaiting_validation`; `reopen` clears the claim and returns the order to `pending`, so the
    customer's paid order can be submitted once more (staff confirmed the authority holds none). ⛔ Moves
    no money: a refund stays the admin order refund, as Zinn® credit. Acts in the row's own org scope
    and is audit-logged (`certificates.held_order.released`). `409` when the order is not held, `422`
    for a bad body. Requires staff + `billing.refund`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReleaseAdminCertificateOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCertificateOrder | Error]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReleaseAdminCertificateOrderBody,
) -> AdminCertificateOrder | Error | None:
    """Release ONE held certificate order (staff).

     ⚖️ A paid certificate the authority did not confirm (or whose account lapsed before it was bought)
    is `held`, never refunded or cancelled automatically. Staff settle it here. `attach` records the
    authority's order reference (the authority DOES hold the order; `vendor_ref` required) and moves it
    to `awaiting_validation`; `reopen` clears the claim and returns the order to `pending`, so the
    customer's paid order can be submitted once more (staff confirmed the authority holds none). ⛔ Moves
    no money: a refund stays the admin order refund, as Zinn® credit. Acts in the row's own org scope
    and is audit-logged (`certificates.held_order.released`). `409` when the order is not held, `422`
    for a bad body. Requires staff + `billing.refund`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReleaseAdminCertificateOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCertificateOrder | Error
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
