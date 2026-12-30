from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.closure_result import ClosureResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/orgs/{org_id}".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ClosureResult | Error | None:
    if response.status_code == 200:
        response_200 = ClosureResult.from_dict(response.json())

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
) -> Response[ClosureResult | Error]:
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
) -> Response[ClosureResult | Error]:
    """Close an organization.

     While the account is suspended or has an overdue payment this answers `403` `ACCOUNT_RESTRICTED`,
    with the reason and what to do first. Closes the account: re-parents its client orgs to Zinn®
    (D-W15-11), tears every one of its own sites down through the ordinary `SiteTeardownWorkflow` (so
    they land in `DeletedSite` and stay restorable for the whole retention window), and **keeps its
    domains renewing** (D-W15-12). It also **switches renewal off on every one of the org's own
    subscriptions** and cancels any PayPal agreement, so a closed organization is never charged again:
    each paid period runs out and the subscription expires, with no refund or proration. Its still-
    active trials are **cancelled** (`trials_canceled`), so a closed organization is never counted as
    trialling. Its unpaid orders are **cancelled** (`orders_canceled`) and its open baskets
    **abandoned** (`carts_abandoned`), so nothing is left to pay or to be reminded about. Its DNS zone
    records are deleted (`dns_zones_deleted`). Requires `org.delete` **on that org** — held by the
    customer `owner` and by `super_admin`, so this is a customer's own decision as well as a staff one.

    ⛔ **An org that owes money is suspended, never torn down** (D-W15-13): the balance check runs first,
    performs the suspension itself, and answers **409**. Closing is not a route out of an unpaid
    invoice.

    ⛔ Answers **200 with the result**, not 204: `failures` is what says a run was partial and left the
    org OPEN for a retry, and the counts are what an operator reconciles a vendor invoice against.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClosureResult | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ClosureResult | Error | None:
    """Close an organization.

     While the account is suspended or has an overdue payment this answers `403` `ACCOUNT_RESTRICTED`,
    with the reason and what to do first. Closes the account: re-parents its client orgs to Zinn®
    (D-W15-11), tears every one of its own sites down through the ordinary `SiteTeardownWorkflow` (so
    they land in `DeletedSite` and stay restorable for the whole retention window), and **keeps its
    domains renewing** (D-W15-12). It also **switches renewal off on every one of the org's own
    subscriptions** and cancels any PayPal agreement, so a closed organization is never charged again:
    each paid period runs out and the subscription expires, with no refund or proration. Its still-
    active trials are **cancelled** (`trials_canceled`), so a closed organization is never counted as
    trialling. Its unpaid orders are **cancelled** (`orders_canceled`) and its open baskets
    **abandoned** (`carts_abandoned`), so nothing is left to pay or to be reminded about. Its DNS zone
    records are deleted (`dns_zones_deleted`). Requires `org.delete` **on that org** — held by the
    customer `owner` and by `super_admin`, so this is a customer's own decision as well as a staff one.

    ⛔ **An org that owes money is suspended, never torn down** (D-W15-13): the balance check runs first,
    performs the suspension itself, and answers **409**. Closing is not a route out of an unpaid
    invoice.

    ⛔ Answers **200 with the result**, not 204: `failures` is what says a run was partial and left the
    org OPEN for a retry, and the counts are what an operator reconciles a vendor invoice against.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClosureResult | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ClosureResult | Error]:
    """Close an organization.

     While the account is suspended or has an overdue payment this answers `403` `ACCOUNT_RESTRICTED`,
    with the reason and what to do first. Closes the account: re-parents its client orgs to Zinn®
    (D-W15-11), tears every one of its own sites down through the ordinary `SiteTeardownWorkflow` (so
    they land in `DeletedSite` and stay restorable for the whole retention window), and **keeps its
    domains renewing** (D-W15-12). It also **switches renewal off on every one of the org's own
    subscriptions** and cancels any PayPal agreement, so a closed organization is never charged again:
    each paid period runs out and the subscription expires, with no refund or proration. Its still-
    active trials are **cancelled** (`trials_canceled`), so a closed organization is never counted as
    trialling. Its unpaid orders are **cancelled** (`orders_canceled`) and its open baskets
    **abandoned** (`carts_abandoned`), so nothing is left to pay or to be reminded about. Its DNS zone
    records are deleted (`dns_zones_deleted`). Requires `org.delete` **on that org** — held by the
    customer `owner` and by `super_admin`, so this is a customer's own decision as well as a staff one.

    ⛔ **An org that owes money is suspended, never torn down** (D-W15-13): the balance check runs first,
    performs the suspension itself, and answers **409**. Closing is not a route out of an unpaid
    invoice.

    ⛔ Answers **200 with the result**, not 204: `failures` is what says a run was partial and left the
    org OPEN for a retry, and the counts are what an operator reconciles a vendor invoice against.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClosureResult | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ClosureResult | Error | None:
    """Close an organization.

     While the account is suspended or has an overdue payment this answers `403` `ACCOUNT_RESTRICTED`,
    with the reason and what to do first. Closes the account: re-parents its client orgs to Zinn®
    (D-W15-11), tears every one of its own sites down through the ordinary `SiteTeardownWorkflow` (so
    they land in `DeletedSite` and stay restorable for the whole retention window), and **keeps its
    domains renewing** (D-W15-12). It also **switches renewal off on every one of the org's own
    subscriptions** and cancels any PayPal agreement, so a closed organization is never charged again:
    each paid period runs out and the subscription expires, with no refund or proration. Its still-
    active trials are **cancelled** (`trials_canceled`), so a closed organization is never counted as
    trialling. Its unpaid orders are **cancelled** (`orders_canceled`) and its open baskets
    **abandoned** (`carts_abandoned`), so nothing is left to pay or to be reminded about. Its DNS zone
    records are deleted (`dns_zones_deleted`). Requires `org.delete` **on that org** — held by the
    customer `owner` and by `super_admin`, so this is a customer's own decision as well as a staff one.

    ⛔ **An org that owes money is suspended, never torn down** (D-W15-13): the balance check runs first,
    performs the suspension itself, and answers **409**. Closing is not a route out of an unpaid
    invoice.

    ⛔ Answers **200 with the result**, not 204: `failures` is what says a run was partial and left the
    org OPEN for a retry, and the counts are what an operator reconciles a vendor invoice against.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClosureResult | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
