from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_orphan_debit_resolution import AdminOrphanDebitResolution
from ...models.admin_orphan_debit_resolve_request import AdminOrphanDebitResolveRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    debit_id: UUID,
    *,
    body: AdminOrphanDebitResolveRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/orphan-debits/{debit_id}/resolve".format(
            debit_id=quote(str(debit_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminOrphanDebitResolution | Error | None:
    if response.status_code == 200:
        response_200 = AdminOrphanDebitResolution.from_dict(response.json())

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
) -> Response[AdminOrphanDebitResolution | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    debit_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminOrphanDebitResolveRequest,
) -> Response[AdminOrphanDebitResolution | Error]:
    """Resolve one orphan wallet debit ONCE — apply it to the order, or give it back as credit (staff,
    audit-logged).

     Records ONE resolution per debit and carries it out in the debit's own org scope. `apply` settles
    the order from the debit already taken (no second debit) and is refused (409, `details[0].code`)
    unless the order still awaits payment (`order_not_awaiting`) and the debit covers its whole total
    (`amount_mismatch`). When a later credit to the org names the order/debit OR equals the amount, both
    actions answer **422 `later_credit_found`** whose detail names that credit (`credit_id`,
    `credit_at`; staff only) and nothing is recorded: `apply` is never allowed then (it would pay the
    customer twice); `give_back` may be repeated WITH `already_given_back: true` (and the required
    reason) to record the debit as already given back, which moves NO money and names the found credit
    on the resolution and the audit row. `already_given_back: true` with no such later credit is refused
    422 `no_later_credit` (it never closes a debit without money given back); with `apply` it is refused
    422 `bad_action`. Otherwise `give_back` credits the amount back to the wallet (credit only, never a
    card). The two exclude each other (`other_action_taken`); a second press of the same action returns
    the first result with `created: false` and writes no second audit row. Audit actions
    `orphan_debit.apply` / `orphan_debit.give_back` (platform rows; the org in metadata). Requires staff
    + `billing.entitlement.manage`.

    Args:
        debit_id (UUID):
        body (AdminOrphanDebitResolveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOrphanDebitResolution | Error]
    """

    kwargs = _get_kwargs(
        debit_id=debit_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    debit_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminOrphanDebitResolveRequest,
) -> AdminOrphanDebitResolution | Error | None:
    """Resolve one orphan wallet debit ONCE — apply it to the order, or give it back as credit (staff,
    audit-logged).

     Records ONE resolution per debit and carries it out in the debit's own org scope. `apply` settles
    the order from the debit already taken (no second debit) and is refused (409, `details[0].code`)
    unless the order still awaits payment (`order_not_awaiting`) and the debit covers its whole total
    (`amount_mismatch`). When a later credit to the org names the order/debit OR equals the amount, both
    actions answer **422 `later_credit_found`** whose detail names that credit (`credit_id`,
    `credit_at`; staff only) and nothing is recorded: `apply` is never allowed then (it would pay the
    customer twice); `give_back` may be repeated WITH `already_given_back: true` (and the required
    reason) to record the debit as already given back, which moves NO money and names the found credit
    on the resolution and the audit row. `already_given_back: true` with no such later credit is refused
    422 `no_later_credit` (it never closes a debit without money given back); with `apply` it is refused
    422 `bad_action`. Otherwise `give_back` credits the amount back to the wallet (credit only, never a
    card). The two exclude each other (`other_action_taken`); a second press of the same action returns
    the first result with `created: false` and writes no second audit row. Audit actions
    `orphan_debit.apply` / `orphan_debit.give_back` (platform rows; the org in metadata). Requires staff
    + `billing.entitlement.manage`.

    Args:
        debit_id (UUID):
        body (AdminOrphanDebitResolveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOrphanDebitResolution | Error
    """

    return sync_detailed(
        debit_id=debit_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    debit_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminOrphanDebitResolveRequest,
) -> Response[AdminOrphanDebitResolution | Error]:
    """Resolve one orphan wallet debit ONCE — apply it to the order, or give it back as credit (staff,
    audit-logged).

     Records ONE resolution per debit and carries it out in the debit's own org scope. `apply` settles
    the order from the debit already taken (no second debit) and is refused (409, `details[0].code`)
    unless the order still awaits payment (`order_not_awaiting`) and the debit covers its whole total
    (`amount_mismatch`). When a later credit to the org names the order/debit OR equals the amount, both
    actions answer **422 `later_credit_found`** whose detail names that credit (`credit_id`,
    `credit_at`; staff only) and nothing is recorded: `apply` is never allowed then (it would pay the
    customer twice); `give_back` may be repeated WITH `already_given_back: true` (and the required
    reason) to record the debit as already given back, which moves NO money and names the found credit
    on the resolution and the audit row. `already_given_back: true` with no such later credit is refused
    422 `no_later_credit` (it never closes a debit without money given back); with `apply` it is refused
    422 `bad_action`. Otherwise `give_back` credits the amount back to the wallet (credit only, never a
    card). The two exclude each other (`other_action_taken`); a second press of the same action returns
    the first result with `created: false` and writes no second audit row. Audit actions
    `orphan_debit.apply` / `orphan_debit.give_back` (platform rows; the org in metadata). Requires staff
    + `billing.entitlement.manage`.

    Args:
        debit_id (UUID):
        body (AdminOrphanDebitResolveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOrphanDebitResolution | Error]
    """

    kwargs = _get_kwargs(
        debit_id=debit_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    debit_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminOrphanDebitResolveRequest,
) -> AdminOrphanDebitResolution | Error | None:
    """Resolve one orphan wallet debit ONCE — apply it to the order, or give it back as credit (staff,
    audit-logged).

     Records ONE resolution per debit and carries it out in the debit's own org scope. `apply` settles
    the order from the debit already taken (no second debit) and is refused (409, `details[0].code`)
    unless the order still awaits payment (`order_not_awaiting`) and the debit covers its whole total
    (`amount_mismatch`). When a later credit to the org names the order/debit OR equals the amount, both
    actions answer **422 `later_credit_found`** whose detail names that credit (`credit_id`,
    `credit_at`; staff only) and nothing is recorded: `apply` is never allowed then (it would pay the
    customer twice); `give_back` may be repeated WITH `already_given_back: true` (and the required
    reason) to record the debit as already given back, which moves NO money and names the found credit
    on the resolution and the audit row. `already_given_back: true` with no such later credit is refused
    422 `no_later_credit` (it never closes a debit without money given back); with `apply` it is refused
    422 `bad_action`. Otherwise `give_back` credits the amount back to the wallet (credit only, never a
    card). The two exclude each other (`other_action_taken`); a second press of the same action returns
    the first result with `created: false` and writes no second audit row. Audit actions
    `orphan_debit.apply` / `orphan_debit.give_back` (platform rows; the org in metadata). Requires staff
    + `billing.entitlement.manage`.

    Args:
        debit_id (UUID):
        body (AdminOrphanDebitResolveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOrphanDebitResolution | Error
    """

    return (
        await asyncio_detailed(
            debit_id=debit_id,
            client=client,
            body=body,
        )
    ).parsed
