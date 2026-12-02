from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_extra_grant_request import AdminExtraGrantRequest
from ...models.error import Error
from ...models.staff_extra_purchase import StaffExtraPurchase
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdminExtraGrantRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/extras".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffExtraPurchase | None:
    if response.status_code == 201:
        response_201 = StaffExtraPurchase.from_dict(response.json())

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
) -> Response[Error | StaffExtraPurchase]:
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
    body: AdminExtraGrantRequest,
) -> Response[Error | StaffExtraPurchase]:
    """Give a customer a service free of charge (staff, audit-logged).

     Comps an add-on from the Extras catalogue: creates the purchase at a captured price of **0**,
    records who granted it and why, and hands it to the same fulfilment pipeline a bought purchase uses
    — so a staff-fulfilled service lands in `listExtrasQueue` and an automated one runs the same driver.
    The payment path is never touched. Eligibility is still enforced: an inactive service, or one not
    sold on the site's product line, is refused, because a comp is a decision about price rather than a
    licence to fulfil something we cannot deliver. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminExtraGrantRequest): Comp a service from the Extras catalogue to a customer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffExtraPurchase]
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
    body: AdminExtraGrantRequest,
) -> Error | StaffExtraPurchase | None:
    """Give a customer a service free of charge (staff, audit-logged).

     Comps an add-on from the Extras catalogue: creates the purchase at a captured price of **0**,
    records who granted it and why, and hands it to the same fulfilment pipeline a bought purchase uses
    — so a staff-fulfilled service lands in `listExtrasQueue` and an automated one runs the same driver.
    The payment path is never touched. Eligibility is still enforced: an inactive service, or one not
    sold on the site's product line, is refused, because a comp is a decision about price rather than a
    licence to fulfil something we cannot deliver. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminExtraGrantRequest): Comp a service from the Extras catalogue to a customer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffExtraPurchase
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
    body: AdminExtraGrantRequest,
) -> Response[Error | StaffExtraPurchase]:
    """Give a customer a service free of charge (staff, audit-logged).

     Comps an add-on from the Extras catalogue: creates the purchase at a captured price of **0**,
    records who granted it and why, and hands it to the same fulfilment pipeline a bought purchase uses
    — so a staff-fulfilled service lands in `listExtrasQueue` and an automated one runs the same driver.
    The payment path is never touched. Eligibility is still enforced: an inactive service, or one not
    sold on the site's product line, is refused, because a comp is a decision about price rather than a
    licence to fulfil something we cannot deliver. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminExtraGrantRequest): Comp a service from the Extras catalogue to a customer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffExtraPurchase]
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
    body: AdminExtraGrantRequest,
) -> Error | StaffExtraPurchase | None:
    """Give a customer a service free of charge (staff, audit-logged).

     Comps an add-on from the Extras catalogue: creates the purchase at a captured price of **0**,
    records who granted it and why, and hands it to the same fulfilment pipeline a bought purchase uses
    — so a staff-fulfilled service lands in `listExtrasQueue` and an automated one runs the same driver.
    The payment path is never touched. Eligibility is still enforced: an inactive service, or one not
    sold on the site's product line, is refused, because a comp is a decision about price rather than a
    licence to fulfil something we cannot deliver. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminExtraGrantRequest): Comp a service from the Extras catalogue to a customer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffExtraPurchase
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
