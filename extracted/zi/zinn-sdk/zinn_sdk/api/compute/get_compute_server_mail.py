from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_mail import ComputeServerMail
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/mail".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerMail | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerMail.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerMail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerMail | Error]:
    """The email one of your servers carries, domain by domain.

     One row per live site on the server: its domain, the state of its mail service (`status`, `null`
    when the domain has no mail yet), how many mailboxes it has (pending or active; a mailbox being
    deleted is not counted), the space they use in MB, and `on_this_server`, true when the domain's mail
    runs on this server's own mail server. Email on a managed server is included, with no mailbox limit.
    Outbound mail relays through `relay_host`. Read from the platform's records, never from the server.
    The mail detail is filled only when the caller also holds `mail.view` in the server's org
    (`mail_visible`); otherwise only the domains are listed. `reason` is `not_managed` when the platform
    does not run this server as a site host. Requires `sites.view`; `404` for a server that is not the
    caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerMail | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerMail | Error | None:
    """The email one of your servers carries, domain by domain.

     One row per live site on the server: its domain, the state of its mail service (`status`, `null`
    when the domain has no mail yet), how many mailboxes it has (pending or active; a mailbox being
    deleted is not counted), the space they use in MB, and `on_this_server`, true when the domain's mail
    runs on this server's own mail server. Email on a managed server is included, with no mailbox limit.
    Outbound mail relays through `relay_host`. Read from the platform's records, never from the server.
    The mail detail is filled only when the caller also holds `mail.view` in the server's org
    (`mail_visible`); otherwise only the domains are listed. `reason` is `not_managed` when the platform
    does not run this server as a site host. Requires `sites.view`; `404` for a server that is not the
    caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerMail | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerMail | Error]:
    """The email one of your servers carries, domain by domain.

     One row per live site on the server: its domain, the state of its mail service (`status`, `null`
    when the domain has no mail yet), how many mailboxes it has (pending or active; a mailbox being
    deleted is not counted), the space they use in MB, and `on_this_server`, true when the domain's mail
    runs on this server's own mail server. Email on a managed server is included, with no mailbox limit.
    Outbound mail relays through `relay_host`. Read from the platform's records, never from the server.
    The mail detail is filled only when the caller also holds `mail.view` in the server's org
    (`mail_visible`); otherwise only the domains are listed. `reason` is `not_managed` when the platform
    does not run this server as a site host. Requires `sites.view`; `404` for a server that is not the
    caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerMail | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerMail | Error | None:
    """The email one of your servers carries, domain by domain.

     One row per live site on the server: its domain, the state of its mail service (`status`, `null`
    when the domain has no mail yet), how many mailboxes it has (pending or active; a mailbox being
    deleted is not counted), the space they use in MB, and `on_this_server`, true when the domain's mail
    runs on this server's own mail server. Email on a managed server is included, with no mailbox limit.
    Outbound mail relays through `relay_host`. Read from the platform's records, never from the server.
    The mail detail is filled only when the caller also holds `mail.view` in the server's org
    (`mail_visible`); otherwise only the domains are listed. `reason` is `not_managed` when the platform
    does not run this server as a site host. Requires `sites.view`; `404` for a server that is not the
    caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerMail | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
