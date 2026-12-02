from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_org_wallet import AdminOrgWallet
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id: UUID,
    *,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/customers/{org_id}/wallet".format(
            org_id=quote(str(org_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminOrgWallet | Error | None:
    if response.status_code == 200:
        response_200 = AdminOrgWallet.from_dict(response.json())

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
) -> Response[AdminOrgWallet | Error]:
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
    currency: str | Unset = UNSET,
) -> Response[AdminOrgWallet | Error]:
    """A customer's credit wallet, for staff.

     What the customer's own screen shows, plus the two things support actually gets asked about: **why a
    crypto top-up credited less than it quoted** (the four money figures on each top-up), and **whether
    their automatic top-up has quietly disarmed** after three failed attempts — the state a customer is
    least likely to have noticed and most likely to be complaining about the consequences of.

    ⛔ **Read-only, and the missing action is the point.** Granting credit already exists (`POST
    /v1/admin/customers/{orgId}/subscription/grant`, audit-logged), and correcting a grant has its own
    endpoint below. The one write a support agent would reach for — refunding a top-up — is forbidden:
    ⚖️ *"credit is not returnable ever, even on account closure etc."* (owner, 2026-08-22). Requires
    staff `billing.entitlement.manage`.

    ⛔⛔ This description said a mistake *"is corrected with a compensating grant"* until 2026-09-08, and
    that was never possible: a grant must be positive, so nothing about a second one reduces a balance.
    The advice read as reassuring and would have failed the first support agent who tried it. `POST
    .../wallet/corrections` is the real answer.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOrgWallet | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> AdminOrgWallet | Error | None:
    """A customer's credit wallet, for staff.

     What the customer's own screen shows, plus the two things support actually gets asked about: **why a
    crypto top-up credited less than it quoted** (the four money figures on each top-up), and **whether
    their automatic top-up has quietly disarmed** after three failed attempts — the state a customer is
    least likely to have noticed and most likely to be complaining about the consequences of.

    ⛔ **Read-only, and the missing action is the point.** Granting credit already exists (`POST
    /v1/admin/customers/{orgId}/subscription/grant`, audit-logged), and correcting a grant has its own
    endpoint below. The one write a support agent would reach for — refunding a top-up — is forbidden:
    ⚖️ *"credit is not returnable ever, even on account closure etc."* (owner, 2026-08-22). Requires
    staff `billing.entitlement.manage`.

    ⛔⛔ This description said a mistake *"is corrected with a compensating grant"* until 2026-09-08, and
    that was never possible: a grant must be positive, so nothing about a second one reduces a balance.
    The advice read as reassuring and would have failed the first support agent who tried it. `POST
    .../wallet/corrections` is the real answer.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOrgWallet | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Response[AdminOrgWallet | Error]:
    """A customer's credit wallet, for staff.

     What the customer's own screen shows, plus the two things support actually gets asked about: **why a
    crypto top-up credited less than it quoted** (the four money figures on each top-up), and **whether
    their automatic top-up has quietly disarmed** after three failed attempts — the state a customer is
    least likely to have noticed and most likely to be complaining about the consequences of.

    ⛔ **Read-only, and the missing action is the point.** Granting credit already exists (`POST
    /v1/admin/customers/{orgId}/subscription/grant`, audit-logged), and correcting a grant has its own
    endpoint below. The one write a support agent would reach for — refunding a top-up — is forbidden:
    ⚖️ *"credit is not returnable ever, even on account closure etc."* (owner, 2026-08-22). Requires
    staff `billing.entitlement.manage`.

    ⛔⛔ This description said a mistake *"is corrected with a compensating grant"* until 2026-09-08, and
    that was never possible: a grant must be positive, so nothing about a second one reduces a balance.
    The advice read as reassuring and would have failed the first support agent who tried it. `POST
    .../wallet/corrections` is the real answer.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOrgWallet | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> AdminOrgWallet | Error | None:
    """A customer's credit wallet, for staff.

     What the customer's own screen shows, plus the two things support actually gets asked about: **why a
    crypto top-up credited less than it quoted** (the four money figures on each top-up), and **whether
    their automatic top-up has quietly disarmed** after three failed attempts — the state a customer is
    least likely to have noticed and most likely to be complaining about the consequences of.

    ⛔ **Read-only, and the missing action is the point.** Granting credit already exists (`POST
    /v1/admin/customers/{orgId}/subscription/grant`, audit-logged), and correcting a grant has its own
    endpoint below. The one write a support agent would reach for — refunding a top-up — is forbidden:
    ⚖️ *"credit is not returnable ever, even on account closure etc."* (owner, 2026-08-22). Requires
    staff `billing.entitlement.manage`.

    ⛔⛔ This description said a mistake *"is corrected with a compensating grant"* until 2026-09-08, and
    that was never possible: a grant must be positive, so nothing about a second one reduces a balance.
    The advice read as reassuring and would have failed the first support agent who tried it. `POST
    .../wallet/corrections` is the real answer.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOrgWallet | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            currency=currency,
        )
    ).parsed
