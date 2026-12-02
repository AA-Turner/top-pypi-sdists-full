from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_external_backup_request import ConnectExternalBackupRequest
from ...models.error import Error
from ...models.external_backup_connection import ExternalBackupConnection
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: ConnectExternalBackupRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/external-backup".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExternalBackupConnection | None:
    if response.status_code == 200:
        response_200 = ExternalBackupConnection.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ExternalBackupConnection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectExternalBackupRequest,
) -> Response[Error | ExternalBackupConnection]:
    """Connect an externally hosted site so we can back it up.

     Configures one of two channels.

    `connector` — the customer installs the Zinn® Connector plugin and pairs it. Nothing else is needed
    and we never hold a server credential. The plugin makes outbound calls only; it opens no route on
    their site. Backup only: it cannot restore.

    `ssh` — the customer gives us a host, a username, the document root and a private key. This channel
    can also **push a site back**, including when the site itself will not load, which is the only way a
    one-click restore can be honest.

    `ssh_secret` is write-only. It goes straight to our secret store and only a pointer to it is kept;
    it is never returned by this or any other endpoint. Connecting a `connector` site mints a fresh
    plugin token and returns it **once** as `job_token`, for the customer to paste into the plugin; re-
    connecting invalidates whatever the previous install held.

    Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConnectExternalBackupRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExternalBackupConnection]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectExternalBackupRequest,
) -> Error | ExternalBackupConnection | None:
    """Connect an externally hosted site so we can back it up.

     Configures one of two channels.

    `connector` — the customer installs the Zinn® Connector plugin and pairs it. Nothing else is needed
    and we never hold a server credential. The plugin makes outbound calls only; it opens no route on
    their site. Backup only: it cannot restore.

    `ssh` — the customer gives us a host, a username, the document root and a private key. This channel
    can also **push a site back**, including when the site itself will not load, which is the only way a
    one-click restore can be honest.

    `ssh_secret` is write-only. It goes straight to our secret store and only a pointer to it is kept;
    it is never returned by this or any other endpoint. Connecting a `connector` site mints a fresh
    plugin token and returns it **once** as `job_token`, for the customer to paste into the plugin; re-
    connecting invalidates whatever the previous install held.

    Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConnectExternalBackupRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExternalBackupConnection
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectExternalBackupRequest,
) -> Response[Error | ExternalBackupConnection]:
    """Connect an externally hosted site so we can back it up.

     Configures one of two channels.

    `connector` — the customer installs the Zinn® Connector plugin and pairs it. Nothing else is needed
    and we never hold a server credential. The plugin makes outbound calls only; it opens no route on
    their site. Backup only: it cannot restore.

    `ssh` — the customer gives us a host, a username, the document root and a private key. This channel
    can also **push a site back**, including when the site itself will not load, which is the only way a
    one-click restore can be honest.

    `ssh_secret` is write-only. It goes straight to our secret store and only a pointer to it is kept;
    it is never returned by this or any other endpoint. Connecting a `connector` site mints a fresh
    plugin token and returns it **once** as `job_token`, for the customer to paste into the plugin; re-
    connecting invalidates whatever the previous install held.

    Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConnectExternalBackupRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExternalBackupConnection]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectExternalBackupRequest,
) -> Error | ExternalBackupConnection | None:
    """Connect an externally hosted site so we can back it up.

     Configures one of two channels.

    `connector` — the customer installs the Zinn® Connector plugin and pairs it. Nothing else is needed
    and we never hold a server credential. The plugin makes outbound calls only; it opens no route on
    their site. Backup only: it cannot restore.

    `ssh` — the customer gives us a host, a username, the document root and a private key. This channel
    can also **push a site back**, including when the site itself will not load, which is the only way a
    one-click restore can be honest.

    `ssh_secret` is write-only. It goes straight to our secret store and only a pointer to it is kept;
    it is never returned by this or any other endpoint. Connecting a `connector` site mints a fresh
    plugin token and returns it **once** as `job_token`, for the customer to paste into the plugin; re-
    connecting invalidates whatever the previous install held.

    Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConnectExternalBackupRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExternalBackupConnection
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
