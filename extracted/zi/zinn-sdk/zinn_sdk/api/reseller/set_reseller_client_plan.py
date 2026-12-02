from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_client_plan import ResellerClientPlan
from ...models.reseller_client_plan_set import ResellerClientPlanSet
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id_path: UUID,
    *,
    body: ResellerClientPlanSet,
    org_id_query: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id_query: str | Unset = UNSET
    if not isinstance(org_id_query, Unset):
        json_org_id_query = str(org_id_query)
    params["org_id"] = json_org_id_query

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/clients/{org_id_path}/plan".format(
            org_id_path=quote(str(org_id_path), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerClientPlan | None:
    if response.status_code == 200:
        response_200 = ResellerClientPlan.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ResellerClientPlan.from_dict(response.json())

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
) -> Response[Error | ResellerClientPlan]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientPlanSet,
    org_id_query: UUID | Unset = UNSET,
) -> Response[Error | ResellerClientPlan]:
    """Put a client on a plan — call this before provisioning their first service.

     Grants the client organization the plan your product sells, and returns the `subscription_id` to
    pass to `createSite`. Requires `reseller.provision`.

    ⛔⛔ **A provisioning module MUST call this before `createSite`, and omitting it is a silent, total
    loss of the invoice.** A newly created organization has no subscription, and `createSite` has no
    plan field — so a site provisioned without one lands with no plan at all. Your wholesale statement
    is built from your clients' live subscriptions, so there is no line for that service and Zinn® bills
    you nothing while the hosting runs; the client inherits no entitlements, so no quota is applied to
    their box; and `changeResellerServicePackage` has nothing to change, so an upgrade you sell cannot
    be performed. Nothing anywhere reports this — the site provisions and serves perfectly.

    **Your client is never invoiced by Zinn®.** The subscription is granted comped: it exists to carry
    entitlements and to put a line on *your* wholesale statement, and our renewal billing skips it. You
    bill your client; we bill you.

    **A second service for the same client.** On the **same** plan this is a no-op and returns `200`
    with `created: false` — the plan's own site allowance covers the extra site, so nothing further is
    granted and a retried provision cannot disturb the subscription it is re-establishing. On a
    **different** plan it is refused `422`, because replacing the live plan would leave one of the two
    services unbilled. Either sell both on the same plan, or set the client up as a separate client
    record. To move a client to a different plan, use `changeResellerServicePackage` on the service.

    `422` for an unknown plan code and for a plan that is not for sale. `409` when the client's existing
    usage does not fit the plan being granted, with the real numbers.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientPlanSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientPlan]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        body=body,
        org_id_query=org_id_query,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientPlanSet,
    org_id_query: UUID | Unset = UNSET,
) -> Error | ResellerClientPlan | None:
    """Put a client on a plan — call this before provisioning their first service.

     Grants the client organization the plan your product sells, and returns the `subscription_id` to
    pass to `createSite`. Requires `reseller.provision`.

    ⛔⛔ **A provisioning module MUST call this before `createSite`, and omitting it is a silent, total
    loss of the invoice.** A newly created organization has no subscription, and `createSite` has no
    plan field — so a site provisioned without one lands with no plan at all. Your wholesale statement
    is built from your clients' live subscriptions, so there is no line for that service and Zinn® bills
    you nothing while the hosting runs; the client inherits no entitlements, so no quota is applied to
    their box; and `changeResellerServicePackage` has nothing to change, so an upgrade you sell cannot
    be performed. Nothing anywhere reports this — the site provisions and serves perfectly.

    **Your client is never invoiced by Zinn®.** The subscription is granted comped: it exists to carry
    entitlements and to put a line on *your* wholesale statement, and our renewal billing skips it. You
    bill your client; we bill you.

    **A second service for the same client.** On the **same** plan this is a no-op and returns `200`
    with `created: false` — the plan's own site allowance covers the extra site, so nothing further is
    granted and a retried provision cannot disturb the subscription it is re-establishing. On a
    **different** plan it is refused `422`, because replacing the live plan would leave one of the two
    services unbilled. Either sell both on the same plan, or set the client up as a separate client
    record. To move a client to a different plan, use `changeResellerServicePackage` on the service.

    `422` for an unknown plan code and for a plan that is not for sale. `409` when the client's existing
    usage does not fit the plan being granted, with the real numbers.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientPlanSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientPlan
    """

    return sync_detailed(
        org_id_path=org_id_path,
        client=client,
        body=body,
        org_id_query=org_id_query,
    ).parsed


async def asyncio_detailed(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientPlanSet,
    org_id_query: UUID | Unset = UNSET,
) -> Response[Error | ResellerClientPlan]:
    """Put a client on a plan — call this before provisioning their first service.

     Grants the client organization the plan your product sells, and returns the `subscription_id` to
    pass to `createSite`. Requires `reseller.provision`.

    ⛔⛔ **A provisioning module MUST call this before `createSite`, and omitting it is a silent, total
    loss of the invoice.** A newly created organization has no subscription, and `createSite` has no
    plan field — so a site provisioned without one lands with no plan at all. Your wholesale statement
    is built from your clients' live subscriptions, so there is no line for that service and Zinn® bills
    you nothing while the hosting runs; the client inherits no entitlements, so no quota is applied to
    their box; and `changeResellerServicePackage` has nothing to change, so an upgrade you sell cannot
    be performed. Nothing anywhere reports this — the site provisions and serves perfectly.

    **Your client is never invoiced by Zinn®.** The subscription is granted comped: it exists to carry
    entitlements and to put a line on *your* wholesale statement, and our renewal billing skips it. You
    bill your client; we bill you.

    **A second service for the same client.** On the **same** plan this is a no-op and returns `200`
    with `created: false` — the plan's own site allowance covers the extra site, so nothing further is
    granted and a retried provision cannot disturb the subscription it is re-establishing. On a
    **different** plan it is refused `422`, because replacing the live plan would leave one of the two
    services unbilled. Either sell both on the same plan, or set the client up as a separate client
    record. To move a client to a different plan, use `changeResellerServicePackage` on the service.

    `422` for an unknown plan code and for a plan that is not for sale. `409` when the client's existing
    usage does not fit the plan being granted, with the real numbers.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientPlanSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientPlan]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        body=body,
        org_id_query=org_id_query,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientPlanSet,
    org_id_query: UUID | Unset = UNSET,
) -> Error | ResellerClientPlan | None:
    """Put a client on a plan — call this before provisioning their first service.

     Grants the client organization the plan your product sells, and returns the `subscription_id` to
    pass to `createSite`. Requires `reseller.provision`.

    ⛔⛔ **A provisioning module MUST call this before `createSite`, and omitting it is a silent, total
    loss of the invoice.** A newly created organization has no subscription, and `createSite` has no
    plan field — so a site provisioned without one lands with no plan at all. Your wholesale statement
    is built from your clients' live subscriptions, so there is no line for that service and Zinn® bills
    you nothing while the hosting runs; the client inherits no entitlements, so no quota is applied to
    their box; and `changeResellerServicePackage` has nothing to change, so an upgrade you sell cannot
    be performed. Nothing anywhere reports this — the site provisions and serves perfectly.

    **Your client is never invoiced by Zinn®.** The subscription is granted comped: it exists to carry
    entitlements and to put a line on *your* wholesale statement, and our renewal billing skips it. You
    bill your client; we bill you.

    **A second service for the same client.** On the **same** plan this is a no-op and returns `200`
    with `created: false` — the plan's own site allowance covers the extra site, so nothing further is
    granted and a retried provision cannot disturb the subscription it is re-establishing. On a
    **different** plan it is refused `422`, because replacing the live plan would leave one of the two
    services unbilled. Either sell both on the same plan, or set the client up as a separate client
    record. To move a client to a different plan, use `changeResellerServicePackage` on the service.

    `422` for an unknown plan code and for a plan that is not for sale. `409` when the client's existing
    usage does not fit the plan being granted, with the real numbers.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientPlanSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientPlan
    """

    return (
        await asyncio_detailed(
            org_id_path=org_id_path,
            client=client,
            body=body,
            org_id_query=org_id_query,
        )
    ).parsed
