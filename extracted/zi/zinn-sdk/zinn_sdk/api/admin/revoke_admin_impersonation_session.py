from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_impersonation_revoke_result import AdminImpersonationRevokeResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    session_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/impersonation/sessions/{session_id}/revoke".format(
            session_id=quote(str(session_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminImpersonationRevokeResult | Error | None:
    if response.status_code == 200:
        response_200 = AdminImpersonationRevokeResult.from_dict(response.json())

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
) -> Response[AdminImpersonationRevokeResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    session_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminImpersonationRevokeResult | Error]:
    """Revoke a live impersonation session by its id (staff, audit-logged).

     Ends any live impersonation session without needing its token (the customer-side `POST
    /v1/access/impersonation/end` needs the impersonated token, so a session whose token was lost could
    otherwise only lapse). Marks the session ended with reason `revoked`; the token is refused on the
    very next request, because the authenticator re-reads the session on every call. Audit-logged as
    `customer.impersonation_revoked` with the revoking staff member and the impersonator. Requires staff
    + `customer.impersonate`. **404** for an unknown id, **409** when the session has already ended or
    expired.

    Args:
        session_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminImpersonationRevokeResult | Error]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    session_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminImpersonationRevokeResult | Error | None:
    """Revoke a live impersonation session by its id (staff, audit-logged).

     Ends any live impersonation session without needing its token (the customer-side `POST
    /v1/access/impersonation/end` needs the impersonated token, so a session whose token was lost could
    otherwise only lapse). Marks the session ended with reason `revoked`; the token is refused on the
    very next request, because the authenticator re-reads the session on every call. Audit-logged as
    `customer.impersonation_revoked` with the revoking staff member and the impersonator. Requires staff
    + `customer.impersonate`. **404** for an unknown id, **409** when the session has already ended or
    expired.

    Args:
        session_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminImpersonationRevokeResult | Error
    """

    return sync_detailed(
        session_id=session_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    session_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminImpersonationRevokeResult | Error]:
    """Revoke a live impersonation session by its id (staff, audit-logged).

     Ends any live impersonation session without needing its token (the customer-side `POST
    /v1/access/impersonation/end` needs the impersonated token, so a session whose token was lost could
    otherwise only lapse). Marks the session ended with reason `revoked`; the token is refused on the
    very next request, because the authenticator re-reads the session on every call. Audit-logged as
    `customer.impersonation_revoked` with the revoking staff member and the impersonator. Requires staff
    + `customer.impersonate`. **404** for an unknown id, **409** when the session has already ended or
    expired.

    Args:
        session_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminImpersonationRevokeResult | Error]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    session_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminImpersonationRevokeResult | Error | None:
    """Revoke a live impersonation session by its id (staff, audit-logged).

     Ends any live impersonation session without needing its token (the customer-side `POST
    /v1/access/impersonation/end` needs the impersonated token, so a session whose token was lost could
    otherwise only lapse). Marks the session ended with reason `revoked`; the token is refused on the
    very next request, because the authenticator re-reads the session on every call. Audit-logged as
    `customer.impersonation_revoked` with the revoking staff member and the impersonator. Requires staff
    + `customer.impersonate`. **404** for an unknown id, **409** when the session has already ended or
    expired.

    Args:
        session_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminImpersonationRevokeResult | Error
    """

    return (
        await asyncio_detailed(
            session_id=session_id,
            client=client,
        )
    ).parsed
