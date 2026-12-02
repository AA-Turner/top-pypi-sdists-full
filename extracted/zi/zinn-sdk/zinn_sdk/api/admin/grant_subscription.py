from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.account_credit import AccountCredit
from ...models.admin_subscription import AdminSubscription
from ...models.admin_subscription_grant_request import AdminSubscriptionGrantRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdminSubscriptionGrantRequest,
    idempotency_key: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/subscription/grant".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AccountCredit | AdminSubscription | Error | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> AccountCredit | AdminSubscription:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = AdminSubscription.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = AccountCredit.from_dict(data)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AccountCredit | AdminSubscription | Error]:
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
    body: AdminSubscriptionGrantRequest,
    idempotency_key: str | Unset = UNSET,
) -> Response[AccountCredit | AdminSubscription | Error]:
    """Grant an org mid-cycle free days or account credit (staff, audit-logged).

     One endpoint for the mid-cycle grants. `kind: "days"` adds `days` free days to the org's live
    subscription (or `subscription_id`) — refused (422, `refusal.admin.grantDaysWhileOwing`) on a
    subscription that owes billing periods, because moving the paid-through date would forgive that debt
    silently (s1014 R40 GAP-9); `kind: "restore_owing"` ("restore now, still owed") brings a
    subscription that owes periods back NOW: it records ONE debt for exactly the owed span at the
    captured price, moves the paid-through date to the end of that span, sets it active, cancels the
    unpaid renewal orders the span covered and restores the services; the next order for the
    subscription carries the debt and pays it first (`reason` required; engine rail only; audit-logged
    `billing.subscription.restore_while_owing`); `kind: "credit"` grants `amount_minor` + `currency`
    account credit (an immutable, positive ledger entry). Requires staff + `billing.entitlement.manage`.
    A `kind: "credit"` grant is replay-safe (CREDITFIX-1121): with an `Idempotency-Key` header the same
    key never grants twice; without one, an identical grant to the same org by the same staff member
    within 60 seconds is treated as the same grant (the same grant from a different staff member is a
    second grant). A duplicate writes no second ledger row, audit entry or e-mail.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (str | Unset):
        body (AdminSubscriptionGrantRequest): A mid-cycle grant. `kind: "days"` needs `days`;
            `kind: "credit"` needs `amount_minor` + `currency`; `kind: "restore_owing"` needs
            `reason`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountCredit | AdminSubscription | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminSubscriptionGrantRequest,
    idempotency_key: str | Unset = UNSET,
) -> AccountCredit | AdminSubscription | Error | None:
    """Grant an org mid-cycle free days or account credit (staff, audit-logged).

     One endpoint for the mid-cycle grants. `kind: "days"` adds `days` free days to the org's live
    subscription (or `subscription_id`) — refused (422, `refusal.admin.grantDaysWhileOwing`) on a
    subscription that owes billing periods, because moving the paid-through date would forgive that debt
    silently (s1014 R40 GAP-9); `kind: "restore_owing"` ("restore now, still owed") brings a
    subscription that owes periods back NOW: it records ONE debt for exactly the owed span at the
    captured price, moves the paid-through date to the end of that span, sets it active, cancels the
    unpaid renewal orders the span covered and restores the services; the next order for the
    subscription carries the debt and pays it first (`reason` required; engine rail only; audit-logged
    `billing.subscription.restore_while_owing`); `kind: "credit"` grants `amount_minor` + `currency`
    account credit (an immutable, positive ledger entry). Requires staff + `billing.entitlement.manage`.
    A `kind: "credit"` grant is replay-safe (CREDITFIX-1121): with an `Idempotency-Key` header the same
    key never grants twice; without one, an identical grant to the same org by the same staff member
    within 60 seconds is treated as the same grant (the same grant from a different staff member is a
    second grant). A duplicate writes no second ledger row, audit entry or e-mail.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (str | Unset):
        body (AdminSubscriptionGrantRequest): A mid-cycle grant. `kind: "days"` needs `days`;
            `kind: "credit"` needs `amount_minor` + `currency`; `kind: "restore_owing"` needs
            `reason`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountCredit | AdminSubscription | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminSubscriptionGrantRequest,
    idempotency_key: str | Unset = UNSET,
) -> Response[AccountCredit | AdminSubscription | Error]:
    """Grant an org mid-cycle free days or account credit (staff, audit-logged).

     One endpoint for the mid-cycle grants. `kind: "days"` adds `days` free days to the org's live
    subscription (or `subscription_id`) — refused (422, `refusal.admin.grantDaysWhileOwing`) on a
    subscription that owes billing periods, because moving the paid-through date would forgive that debt
    silently (s1014 R40 GAP-9); `kind: "restore_owing"` ("restore now, still owed") brings a
    subscription that owes periods back NOW: it records ONE debt for exactly the owed span at the
    captured price, moves the paid-through date to the end of that span, sets it active, cancels the
    unpaid renewal orders the span covered and restores the services; the next order for the
    subscription carries the debt and pays it first (`reason` required; engine rail only; audit-logged
    `billing.subscription.restore_while_owing`); `kind: "credit"` grants `amount_minor` + `currency`
    account credit (an immutable, positive ledger entry). Requires staff + `billing.entitlement.manage`.
    A `kind: "credit"` grant is replay-safe (CREDITFIX-1121): with an `Idempotency-Key` header the same
    key never grants twice; without one, an identical grant to the same org by the same staff member
    within 60 seconds is treated as the same grant (the same grant from a different staff member is a
    second grant). A duplicate writes no second ledger row, audit entry or e-mail.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (str | Unset):
        body (AdminSubscriptionGrantRequest): A mid-cycle grant. `kind: "days"` needs `days`;
            `kind: "credit"` needs `amount_minor` + `currency`; `kind: "restore_owing"` needs
            `reason`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountCredit | AdminSubscription | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminSubscriptionGrantRequest,
    idempotency_key: str | Unset = UNSET,
) -> AccountCredit | AdminSubscription | Error | None:
    """Grant an org mid-cycle free days or account credit (staff, audit-logged).

     One endpoint for the mid-cycle grants. `kind: "days"` adds `days` free days to the org's live
    subscription (or `subscription_id`) — refused (422, `refusal.admin.grantDaysWhileOwing`) on a
    subscription that owes billing periods, because moving the paid-through date would forgive that debt
    silently (s1014 R40 GAP-9); `kind: "restore_owing"` ("restore now, still owed") brings a
    subscription that owes periods back NOW: it records ONE debt for exactly the owed span at the
    captured price, moves the paid-through date to the end of that span, sets it active, cancels the
    unpaid renewal orders the span covered and restores the services; the next order for the
    subscription carries the debt and pays it first (`reason` required; engine rail only; audit-logged
    `billing.subscription.restore_while_owing`); `kind: "credit"` grants `amount_minor` + `currency`
    account credit (an immutable, positive ledger entry). Requires staff + `billing.entitlement.manage`.
    A `kind: "credit"` grant is replay-safe (CREDITFIX-1121): with an `Idempotency-Key` header the same
    key never grants twice; without one, an identical grant to the same org by the same staff member
    within 60 seconds is treated as the same grant (the same grant from a different staff member is a
    second grant). A duplicate writes no second ledger row, audit entry or e-mail.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (str | Unset):
        body (AdminSubscriptionGrantRequest): A mid-cycle grant. `kind: "days"` needs `days`;
            `kind: "credit"` needs `amount_minor` + `currency`; `kind: "restore_owing"` needs
            `reason`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountCredit | AdminSubscription | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
