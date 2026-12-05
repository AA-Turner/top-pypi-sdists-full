from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sftp_allowlist import SftpAllowlist
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    ftp_user_id: str,
    *,
    body: SftpAllowlist,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/ftp-users/{ftp_user_id}/allowed-addresses".format(
            site_id=quote(str(site_id), safe=""),
            ftp_user_id=quote(str(ftp_user_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SftpAllowlist | None:
    if response.status_code == 200:
        response_200 = SftpAllowlist.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SftpAllowlist]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    ftp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SftpAllowlist,
) -> Response[Error | SftpAllowlist]:
    """Choose which addresses may log in to a site by SFTP.

     Replaces the SFTP address allowlist: only these IP addresses or CIDR ranges may log in with the
    site's SFTP keys, every key included (a key added later inherits the list). The server enforces it
    before a session exists. An empty list allows any address. Entries come back in normal form
    (`203.0.113.7`, `203.0.113.0/24`), duplicates dropped; the saved list is also `allowed_from` on
    `listSiteFtpUsers`.

    `422` for an entry that is not an IP address or range, for more than 20 entries, while SFTP is off,
    and on a plan whose SSH access carries SFTP. `404` for a site not on our own servers. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        body (SftpAllowlist): The addresses a site's SFTP keys may log in from; empty means any
            address.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SftpAllowlist]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        ftp_user_id=ftp_user_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    ftp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SftpAllowlist,
) -> Error | SftpAllowlist | None:
    """Choose which addresses may log in to a site by SFTP.

     Replaces the SFTP address allowlist: only these IP addresses or CIDR ranges may log in with the
    site's SFTP keys, every key included (a key added later inherits the list). The server enforces it
    before a session exists. An empty list allows any address. Entries come back in normal form
    (`203.0.113.7`, `203.0.113.0/24`), duplicates dropped; the saved list is also `allowed_from` on
    `listSiteFtpUsers`.

    `422` for an entry that is not an IP address or range, for more than 20 entries, while SFTP is off,
    and on a plan whose SSH access carries SFTP. `404` for a site not on our own servers. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        body (SftpAllowlist): The addresses a site's SFTP keys may log in from; empty means any
            address.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SftpAllowlist
    """

    return sync_detailed(
        site_id=site_id,
        ftp_user_id=ftp_user_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    ftp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SftpAllowlist,
) -> Response[Error | SftpAllowlist]:
    """Choose which addresses may log in to a site by SFTP.

     Replaces the SFTP address allowlist: only these IP addresses or CIDR ranges may log in with the
    site's SFTP keys, every key included (a key added later inherits the list). The server enforces it
    before a session exists. An empty list allows any address. Entries come back in normal form
    (`203.0.113.7`, `203.0.113.0/24`), duplicates dropped; the saved list is also `allowed_from` on
    `listSiteFtpUsers`.

    `422` for an entry that is not an IP address or range, for more than 20 entries, while SFTP is off,
    and on a plan whose SSH access carries SFTP. `404` for a site not on our own servers. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        body (SftpAllowlist): The addresses a site's SFTP keys may log in from; empty means any
            address.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SftpAllowlist]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        ftp_user_id=ftp_user_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    ftp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SftpAllowlist,
) -> Error | SftpAllowlist | None:
    """Choose which addresses may log in to a site by SFTP.

     Replaces the SFTP address allowlist: only these IP addresses or CIDR ranges may log in with the
    site's SFTP keys, every key included (a key added later inherits the list). The server enforces it
    before a session exists. An empty list allows any address. Entries come back in normal form
    (`203.0.113.7`, `203.0.113.0/24`), duplicates dropped; the saved list is also `allowed_from` on
    `listSiteFtpUsers`.

    `422` for an entry that is not an IP address or range, for more than 20 entries, while SFTP is off,
    and on a plan whose SSH access carries SFTP. `404` for a site not on our own servers. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        body (SftpAllowlist): The addresses a site's SFTP keys may log in from; empty means any
            address.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SftpAllowlist
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            ftp_user_id=ftp_user_id,
            client=client,
            body=body,
        )
    ).parsed
