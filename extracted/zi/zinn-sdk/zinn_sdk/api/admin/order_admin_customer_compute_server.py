from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_customer_compute_order import AdminCustomerComputeOrder
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdminCustomerComputeOrder,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/compute-servers".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeServer | Error | None:
    if response.status_code == 202:
        response_202 = ComputeServer.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServer | Error]:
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
    body: AdminCustomerComputeOrder,
) -> Response[ComputeServer | Error]:
    """Place an on-the-house server order into a named customer account.

     The staff route for a complimentary server. `orderComputeServer` cannot reach a customer account
    that already has a member (staff act in a customer account only through a delegation, which ends at
    its first member), so staff name the account in the path and give a reason. The order is staff-
    arranged (no charge to the customer, trust waivers apply) and runs off the request path exactly like
    `orderComputeServer`. Refused (`404`) for an organisation that does not exist or is not a customer
    account. Audit-logged as `compute.server.ordered` with `staff_order` (actor, account, reason).
    Requires the staff key `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminCustomerComputeOrder): The ordinary order body (orderComputeServer) without
            org_id (the path names the account), plus the reason staff must give.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
    body: AdminCustomerComputeOrder,
) -> ComputeServer | Error | None:
    """Place an on-the-house server order into a named customer account.

     The staff route for a complimentary server. `orderComputeServer` cannot reach a customer account
    that already has a member (staff act in a customer account only through a delegation, which ends at
    its first member), so staff name the account in the path and give a reason. The order is staff-
    arranged (no charge to the customer, trust waivers apply) and runs off the request path exactly like
    `orderComputeServer`. Refused (`404`) for an organisation that does not exist or is not a customer
    account. Audit-logged as `compute.server.ordered` with `staff_order` (actor, account, reason).
    Requires the staff key `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminCustomerComputeOrder): The ordinary order body (orderComputeServer) without
            org_id (the path names the account), plus the reason staff must give.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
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
    body: AdminCustomerComputeOrder,
) -> Response[ComputeServer | Error]:
    """Place an on-the-house server order into a named customer account.

     The staff route for a complimentary server. `orderComputeServer` cannot reach a customer account
    that already has a member (staff act in a customer account only through a delegation, which ends at
    its first member), so staff name the account in the path and give a reason. The order is staff-
    arranged (no charge to the customer, trust waivers apply) and runs off the request path exactly like
    `orderComputeServer`. Refused (`404`) for an organisation that does not exist or is not a customer
    account. Audit-logged as `compute.server.ordered` with `staff_order` (actor, account, reason).
    Requires the staff key `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminCustomerComputeOrder): The ordinary order body (orderComputeServer) without
            org_id (the path names the account), plus the reason staff must give.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
    body: AdminCustomerComputeOrder,
) -> ComputeServer | Error | None:
    """Place an on-the-house server order into a named customer account.

     The staff route for a complimentary server. `orderComputeServer` cannot reach a customer account
    that already has a member (staff act in a customer account only through a delegation, which ends at
    its first member), so staff name the account in the path and give a reason. The order is staff-
    arranged (no charge to the customer, trust waivers apply) and runs off the request path exactly like
    `orderComputeServer`. Refused (`404`) for an organisation that does not exist or is not a customer
    account. Audit-logged as `compute.server.ordered` with `staff_order` (actor, account, reason).
    Requires the staff key `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminCustomerComputeOrder): The ordinary order body (orderComputeServer) without
            org_id (the path names the account), plus the reason staff must give.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
