from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_support_credential_secret import PluginSupportCredentialSecret
from ...types import Response


def _get_kwargs(
    ticket_id: UUID,
    credential_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/support/tickets/{ticket_id}/credentials/{credential_id}/reveal".format(
            ticket_id=quote(str(ticket_id), safe=""),
            credential_id=quote(str(credential_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginSupportCredentialSecret | None:
    if response.status_code == 200:
        response_200 = PluginSupportCredentialSecret.from_dict(response.json())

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

    if response.status_code == 410:
        response_410 = Error.from_dict(response.json())

        return response_410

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
) -> Response[Error | PluginSupportCredentialSecret]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ticket_id: UUID,
    credential_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PluginSupportCredentialSecret]:
    """Reveal one site-owner credential on a plugin support ticket.

     Returns the secret a site owner handed us, once, with `Cache-Control: no-store`. Staff only plus
    `tickets.manage`. ⛔ Every call writes an audit event naming the staff member
    (`plugin_support.credential.revealed`) BEFORE the secret is read. A credential purged 30 days after
    its ticket closed answers `410`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        credential_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportCredentialSecret]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        credential_id=credential_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    credential_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PluginSupportCredentialSecret | None:
    """Reveal one site-owner credential on a plugin support ticket.

     Returns the secret a site owner handed us, once, with `Cache-Control: no-store`. Staff only plus
    `tickets.manage`. ⛔ Every call writes an audit event naming the staff member
    (`plugin_support.credential.revealed`) BEFORE the secret is read. A credential purged 30 days after
    its ticket closed answers `410`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        credential_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportCredentialSecret
    """

    return sync_detailed(
        ticket_id=ticket_id,
        credential_id=credential_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    credential_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PluginSupportCredentialSecret]:
    """Reveal one site-owner credential on a plugin support ticket.

     Returns the secret a site owner handed us, once, with `Cache-Control: no-store`. Staff only plus
    `tickets.manage`. ⛔ Every call writes an audit event naming the staff member
    (`plugin_support.credential.revealed`) BEFORE the secret is read. A credential purged 30 days after
    its ticket closed answers `410`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        credential_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportCredentialSecret]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        credential_id=credential_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    credential_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PluginSupportCredentialSecret | None:
    """Reveal one site-owner credential on a plugin support ticket.

     Returns the secret a site owner handed us, once, with `Cache-Control: no-store`. Staff only plus
    `tickets.manage`. ⛔ Every call writes an audit event naming the staff member
    (`plugin_support.credential.revealed`) BEFORE the secret is read. A credential purged 30 days after
    its ticket closed answers `410`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        credential_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportCredentialSecret
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            credential_id=credential_id,
            client=client,
        )
    ).parsed
