from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_abuse_ban_create import AdminAbuseBanCreate
from ...models.admin_abuse_ban_envelope import AdminAbuseBanEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminAbuseBanCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/abuse-bans",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAbuseBanEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminAbuseBanEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AdminAbuseBanEnvelope.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[AdminAbuseBanEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAbuseBanCreate,
) -> Response[AdminAbuseBanEnvelope | Error]:
    """Ban an account (staff, audit-logged).

     Locks the account to billing only (its status becomes `suspended`, which every request honours at
    once), ends the sessions of people whose only account it is, remembers the person by keyed hashes of
    their mailboxes, browsers, IPs, site domains, PayPal payer ids and cards (Stripe fingerprint,
    platform account), and flags (or, with `lock_existing`, locks) every other account sharing one. A
    second ban of the same account adds to the first (`200`, not `201`). `422` for a staff or platform
    account, a closed one or an unknown id. Requires `abuse.manage`.

    Args:
        body (AdminAbuseBanCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAbuseBanEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAbuseBanCreate,
) -> AdminAbuseBanEnvelope | Error | None:
    """Ban an account (staff, audit-logged).

     Locks the account to billing only (its status becomes `suspended`, which every request honours at
    once), ends the sessions of people whose only account it is, remembers the person by keyed hashes of
    their mailboxes, browsers, IPs, site domains, PayPal payer ids and cards (Stripe fingerprint,
    platform account), and flags (or, with `lock_existing`, locks) every other account sharing one. A
    second ban of the same account adds to the first (`200`, not `201`). `422` for a staff or platform
    account, a closed one or an unknown id. Requires `abuse.manage`.

    Args:
        body (AdminAbuseBanCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAbuseBanEnvelope | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAbuseBanCreate,
) -> Response[AdminAbuseBanEnvelope | Error]:
    """Ban an account (staff, audit-logged).

     Locks the account to billing only (its status becomes `suspended`, which every request honours at
    once), ends the sessions of people whose only account it is, remembers the person by keyed hashes of
    their mailboxes, browsers, IPs, site domains, PayPal payer ids and cards (Stripe fingerprint,
    platform account), and flags (or, with `lock_existing`, locks) every other account sharing one. A
    second ban of the same account adds to the first (`200`, not `201`). `422` for a staff or platform
    account, a closed one or an unknown id. Requires `abuse.manage`.

    Args:
        body (AdminAbuseBanCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAbuseBanEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAbuseBanCreate,
) -> AdminAbuseBanEnvelope | Error | None:
    """Ban an account (staff, audit-logged).

     Locks the account to billing only (its status becomes `suspended`, which every request honours at
    once), ends the sessions of people whose only account it is, remembers the person by keyed hashes of
    their mailboxes, browsers, IPs, site domains, PayPal payer ids and cards (Stripe fingerprint,
    platform account), and flags (or, with `lock_existing`, locks) every other account sharing one. A
    second ban of the same account adds to the first (`200`, not `201`). `422` for a staff or platform
    account, a closed one or an unknown id. Requires `abuse.manage`.

    Args:
        body (AdminAbuseBanCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAbuseBanEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
