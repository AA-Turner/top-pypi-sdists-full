from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.impersonation_grant import ImpersonationGrant
from ...models.impersonation_start import ImpersonationStart
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: ImpersonationStart,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/impersonate".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ImpersonationGrant | None:
    if response.status_code == 201:
        response_201 = ImpersonationGrant.from_dict(response.json())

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
) -> Response[Error | ImpersonationGrant]:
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
    body: ImpersonationStart,
) -> Response[Error | ImpersonationGrant]:
    """Begin a support impersonation session (staff, audit-logged).

     Opens a **Zinn-owned impersonation grant** so a staff member can act as the organization's account
    holder for support. Requires staff + `customer.impersonate` (super-admin only).

    The response carries **no token**. `url` points at the customer dashboard with a **single-use ticket
    in its fragment**, which the dashboard exchanges at `POST /v1/access/impersonation/redeem` for a
    session token. A fragment never reaches a server, so the ticket appears in no access log, no
    `Referer` and no proxy trace — and the admin console never holds a customer credential.

    The redeemed token carries an `act` claim naming the staff member, so every action taken while
    impersonating is audit-logged with the real staff actor, and it is confined to the single org named
    here. The session is ended via `POST /v1/access/impersonation/end`, which is an **immediate**
    revocation. Fails **closed** (503) if impersonation is not configured, and returns 409 if the org
    has no account to impersonate.

    A **`reason` is required** (owner ruling 2026-08-15) and is recorded on both the session and the
    audit row. There is deliberately no second approver — this is a single-maintainer platform — and no
    expiry on the reason itself; the accountability control is that no session can exist without one. A
    blank or missing `reason` is refused with 422 **before** any session is minted.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ImpersonationStart): Why a staff member is entering a customer's account. Owner
            ruling 2026-08-15: a reason and an audit log, with no second approver (single-maintainer
            platform) and no time box. The reason is stored on the session AND written into the audit
            row — the audit row being the immutable half, since the session record is edited by exit
            and expiry.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ImpersonationGrant]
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
    body: ImpersonationStart,
) -> Error | ImpersonationGrant | None:
    """Begin a support impersonation session (staff, audit-logged).

     Opens a **Zinn-owned impersonation grant** so a staff member can act as the organization's account
    holder for support. Requires staff + `customer.impersonate` (super-admin only).

    The response carries **no token**. `url` points at the customer dashboard with a **single-use ticket
    in its fragment**, which the dashboard exchanges at `POST /v1/access/impersonation/redeem` for a
    session token. A fragment never reaches a server, so the ticket appears in no access log, no
    `Referer` and no proxy trace — and the admin console never holds a customer credential.

    The redeemed token carries an `act` claim naming the staff member, so every action taken while
    impersonating is audit-logged with the real staff actor, and it is confined to the single org named
    here. The session is ended via `POST /v1/access/impersonation/end`, which is an **immediate**
    revocation. Fails **closed** (503) if impersonation is not configured, and returns 409 if the org
    has no account to impersonate.

    A **`reason` is required** (owner ruling 2026-08-15) and is recorded on both the session and the
    audit row. There is deliberately no second approver — this is a single-maintainer platform — and no
    expiry on the reason itself; the accountability control is that no session can exist without one. A
    blank or missing `reason` is refused with 422 **before** any session is minted.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ImpersonationStart): Why a staff member is entering a customer's account. Owner
            ruling 2026-08-15: a reason and an audit log, with no second approver (single-maintainer
            platform) and no time box. The reason is stored on the session AND written into the audit
            row — the audit row being the immutable half, since the session record is edited by exit
            and expiry.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ImpersonationGrant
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
    body: ImpersonationStart,
) -> Response[Error | ImpersonationGrant]:
    """Begin a support impersonation session (staff, audit-logged).

     Opens a **Zinn-owned impersonation grant** so a staff member can act as the organization's account
    holder for support. Requires staff + `customer.impersonate` (super-admin only).

    The response carries **no token**. `url` points at the customer dashboard with a **single-use ticket
    in its fragment**, which the dashboard exchanges at `POST /v1/access/impersonation/redeem` for a
    session token. A fragment never reaches a server, so the ticket appears in no access log, no
    `Referer` and no proxy trace — and the admin console never holds a customer credential.

    The redeemed token carries an `act` claim naming the staff member, so every action taken while
    impersonating is audit-logged with the real staff actor, and it is confined to the single org named
    here. The session is ended via `POST /v1/access/impersonation/end`, which is an **immediate**
    revocation. Fails **closed** (503) if impersonation is not configured, and returns 409 if the org
    has no account to impersonate.

    A **`reason` is required** (owner ruling 2026-08-15) and is recorded on both the session and the
    audit row. There is deliberately no second approver — this is a single-maintainer platform — and no
    expiry on the reason itself; the accountability control is that no session can exist without one. A
    blank or missing `reason` is refused with 422 **before** any session is minted.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ImpersonationStart): Why a staff member is entering a customer's account. Owner
            ruling 2026-08-15: a reason and an audit log, with no second approver (single-maintainer
            platform) and no time box. The reason is stored on the session AND written into the audit
            row — the audit row being the immutable half, since the session record is edited by exit
            and expiry.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ImpersonationGrant]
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
    body: ImpersonationStart,
) -> Error | ImpersonationGrant | None:
    """Begin a support impersonation session (staff, audit-logged).

     Opens a **Zinn-owned impersonation grant** so a staff member can act as the organization's account
    holder for support. Requires staff + `customer.impersonate` (super-admin only).

    The response carries **no token**. `url` points at the customer dashboard with a **single-use ticket
    in its fragment**, which the dashboard exchanges at `POST /v1/access/impersonation/redeem` for a
    session token. A fragment never reaches a server, so the ticket appears in no access log, no
    `Referer` and no proxy trace — and the admin console never holds a customer credential.

    The redeemed token carries an `act` claim naming the staff member, so every action taken while
    impersonating is audit-logged with the real staff actor, and it is confined to the single org named
    here. The session is ended via `POST /v1/access/impersonation/end`, which is an **immediate**
    revocation. Fails **closed** (503) if impersonation is not configured, and returns 409 if the org
    has no account to impersonate.

    A **`reason` is required** (owner ruling 2026-08-15) and is recorded on both the session and the
    audit row. There is deliberately no second approver — this is a single-maintainer platform — and no
    expiry on the reason itself; the accountability control is that no session can exist without one. A
    blank or missing `reason` is refused with 422 **before** any session is minted.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ImpersonationStart): Why a staff member is entering a customer's account. Owner
            ruling 2026-08-15: a reason and an audit log, with no second approver (single-maintainer
            platform) and no time box. The reason is stored on the session AND written into the audit
            row — the audit row being the immutable half, since the session record is edited by exit
            and expiry.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ImpersonationGrant
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
