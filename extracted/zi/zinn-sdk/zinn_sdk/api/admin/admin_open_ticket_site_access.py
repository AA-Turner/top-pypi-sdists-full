from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wp_login_grant import WpLoginGrant
from ...models.wp_login_request import WpLoginRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    ticket_id: UUID,
    grant_id: UUID,
    *,
    body: WpLoginRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/tickets/{ticket_id}/access/{grant_id}/open".format(
            ticket_id=quote(str(ticket_id), safe=""),
            grant_id=quote(str(grant_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WpLoginGrant | None:
    if response.status_code == 201:
        response_201 = WpLoginGrant.from_dict(response.json())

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
) -> Response[Error | WpLoginGrant]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ticket_id: UUID,
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WpLoginRequest | Unset = UNSET,
) -> Response[Error | WpLoginGrant]:
    """Open the customer's WordPress site as support (one-click wp-admin login).

     "Open site as support" (s1014 L39). Works only while the customer's grant is active — not withdrawn,
    not expired (7 days), ticket not closed — otherwise `409`. Mints a one-click wp-admin login through
    the same path as the customer's own button (preflight, `site.wp_login.issued` audit row), and
    records the use three ways: a `support.access.opened` audit row, an internal note on the ticket, and
    the grant's `use_count` / `last_used_at`. Requires `tickets.manage` in the staff org.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        grant_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WpLoginGrant]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        grant_id=grant_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WpLoginRequest | Unset = UNSET,
) -> Error | WpLoginGrant | None:
    """Open the customer's WordPress site as support (one-click wp-admin login).

     "Open site as support" (s1014 L39). Works only while the customer's grant is active — not withdrawn,
    not expired (7 days), ticket not closed — otherwise `409`. Mints a one-click wp-admin login through
    the same path as the customer's own button (preflight, `site.wp_login.issued` audit row), and
    records the use three ways: a `support.access.opened` audit row, an internal note on the ticket, and
    the grant's `use_count` / `last_used_at`. Requires `tickets.manage` in the staff org.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        grant_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WpLoginGrant
    """

    return sync_detailed(
        ticket_id=ticket_id,
        grant_id=grant_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WpLoginRequest | Unset = UNSET,
) -> Response[Error | WpLoginGrant]:
    """Open the customer's WordPress site as support (one-click wp-admin login).

     "Open site as support" (s1014 L39). Works only while the customer's grant is active — not withdrawn,
    not expired (7 days), ticket not closed — otherwise `409`. Mints a one-click wp-admin login through
    the same path as the customer's own button (preflight, `site.wp_login.issued` audit row), and
    records the use three ways: a `support.access.opened` audit row, an internal note on the ticket, and
    the grant's `use_count` / `last_used_at`. Requires `tickets.manage` in the staff org.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        grant_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WpLoginGrant]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        grant_id=grant_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WpLoginRequest | Unset = UNSET,
) -> Error | WpLoginGrant | None:
    """Open the customer's WordPress site as support (one-click wp-admin login).

     "Open site as support" (s1014 L39). Works only while the customer's grant is active — not withdrawn,
    not expired (7 days), ticket not closed — otherwise `409`. Mints a one-click wp-admin login through
    the same path as the customer's own button (preflight, `site.wp_login.issued` audit row), and
    records the use three ways: a `support.access.opened` audit row, an internal note on the ticket, and
    the grant's `use_count` / `last_used_at`. Requires `tickets.manage` in the staff org.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        grant_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WpLoginGrant
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            grant_id=grant_id,
            client=client,
            body=body,
        )
    ).parsed
