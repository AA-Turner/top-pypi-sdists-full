from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.registrant_email_verification import RegistrantEmailVerification
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/registrant-email-verification/resend".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RegistrantEmailVerification | None:
    if response.status_code == 200:
        response_200 = RegistrantEmailVerification.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RegistrantEmailVerification]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegistrantEmailVerification]:
    """Ask the registrar to send the registrant verification email again.

     Sends the registrar's confirmation email again to the address shown in
    `listRegistrantEmailVerifications`. The registrar restarts the check for that ADDRESS, so every
    pending domain on it is covered, and the registrar may move the deadline (the new one shows at its
    next check). Rate limited per domain and per address: one resend per 15 minutes and at most 3 per 24
    hours (`429` with `Retry-After`). Audit-logged. `409` when the domain has no pending verification;
    `422` when the registrar declines to resend for this address (contact support); `503` when the
    registrar could not be reached (try again later). Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrantEmailVerification]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RegistrantEmailVerification | None:
    """Ask the registrar to send the registrant verification email again.

     Sends the registrar's confirmation email again to the address shown in
    `listRegistrantEmailVerifications`. The registrar restarts the check for that ADDRESS, so every
    pending domain on it is covered, and the registrar may move the deadline (the new one shows at its
    next check). Rate limited per domain and per address: one resend per 15 minutes and at most 3 per 24
    hours (`429` with `Retry-After`). Audit-logged. `409` when the domain has no pending verification;
    `422` when the registrar declines to resend for this address (contact support); `503` when the
    registrar could not be reached (try again later). Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrantEmailVerification
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegistrantEmailVerification]:
    """Ask the registrar to send the registrant verification email again.

     Sends the registrar's confirmation email again to the address shown in
    `listRegistrantEmailVerifications`. The registrar restarts the check for that ADDRESS, so every
    pending domain on it is covered, and the registrar may move the deadline (the new one shows at its
    next check). Rate limited per domain and per address: one resend per 15 minutes and at most 3 per 24
    hours (`429` with `Retry-After`). Audit-logged. `409` when the domain has no pending verification;
    `422` when the registrar declines to resend for this address (contact support); `503` when the
    registrar could not be reached (try again later). Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrantEmailVerification]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RegistrantEmailVerification | None:
    """Ask the registrar to send the registrant verification email again.

     Sends the registrar's confirmation email again to the address shown in
    `listRegistrantEmailVerifications`. The registrar restarts the check for that ADDRESS, so every
    pending domain on it is covered, and the registrar may move the deadline (the new one shows at its
    next check). Rate limited per domain and per address: one resend per 15 minutes and at most 3 per 24
    hours (`429` with `Retry-After`). Audit-logged. `409` when the domain has no pending verification;
    `422` when the registrar declines to resend for this address (contact support); `503` when the
    registrar could not be reached (try again later). Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrantEmailVerification
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
