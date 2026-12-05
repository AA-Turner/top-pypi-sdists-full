from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_site_ftp_user_key_body import AddSiteFtpUserKeyBody
from ...models.error import Error
from ...models.site_ftp_user_key import SiteFtpUserKey
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    ftp_user_id: str,
    *,
    body: AddSiteFtpUserKeyBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/ftp-users/{ftp_user_id}/keys".format(
            site_id=quote(str(site_id), safe=""),
            ftp_user_id=quote(str(ftp_user_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteFtpUserKey | None:
    if response.status_code == 201:
        response_201 = SiteFtpUserKey.from_dict(response.json())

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
) -> Response[Error | SiteFtpUserKey]:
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
    body: AddSiteFtpUserKeyBody,
) -> Response[Error | SiteFtpUserKey]:
    """Add another key to a site's SFTP login.

     Authorises one more public key for the site's SFTP login, beside the key SFTP was switched on with,
    so a second person or machine can connect without sharing a key. To REPLACE the switch-on key, call
    `createSiteFtpUser` again with the new key. How many keys a login may hold is the plan's
    `sftp_keys_max` entitlement, published as `keys_max` on `listSiteFtpUsers`; past it the answer is
    `422` with what to do.

    `422` while SFTP is off, for a key that is not a single valid public key, and on a plan whose SSH
    access carries SFTP (its keys are managed under SSH keys). `404` for a site not on our own servers.
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        body (AddSiteFtpUserKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFtpUserKey]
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
    body: AddSiteFtpUserKeyBody,
) -> Error | SiteFtpUserKey | None:
    """Add another key to a site's SFTP login.

     Authorises one more public key for the site's SFTP login, beside the key SFTP was switched on with,
    so a second person or machine can connect without sharing a key. To REPLACE the switch-on key, call
    `createSiteFtpUser` again with the new key. How many keys a login may hold is the plan's
    `sftp_keys_max` entitlement, published as `keys_max` on `listSiteFtpUsers`; past it the answer is
    `422` with what to do.

    `422` while SFTP is off, for a key that is not a single valid public key, and on a plan whose SSH
    access carries SFTP (its keys are managed under SSH keys). `404` for a site not on our own servers.
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        body (AddSiteFtpUserKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFtpUserKey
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
    body: AddSiteFtpUserKeyBody,
) -> Response[Error | SiteFtpUserKey]:
    """Add another key to a site's SFTP login.

     Authorises one more public key for the site's SFTP login, beside the key SFTP was switched on with,
    so a second person or machine can connect without sharing a key. To REPLACE the switch-on key, call
    `createSiteFtpUser` again with the new key. How many keys a login may hold is the plan's
    `sftp_keys_max` entitlement, published as `keys_max` on `listSiteFtpUsers`; past it the answer is
    `422` with what to do.

    `422` while SFTP is off, for a key that is not a single valid public key, and on a plan whose SSH
    access carries SFTP (its keys are managed under SSH keys). `404` for a site not on our own servers.
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        body (AddSiteFtpUserKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFtpUserKey]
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
    body: AddSiteFtpUserKeyBody,
) -> Error | SiteFtpUserKey | None:
    """Add another key to a site's SFTP login.

     Authorises one more public key for the site's SFTP login, beside the key SFTP was switched on with,
    so a second person or machine can connect without sharing a key. To REPLACE the switch-on key, call
    `createSiteFtpUser` again with the new key. How many keys a login may hold is the plan's
    `sftp_keys_max` entitlement, published as `keys_max` on `listSiteFtpUsers`; past it the answer is
    `422` with what to do.

    `422` while SFTP is off, for a key that is not a single valid public key, and on a plan whose SSH
    access carries SFTP (its keys are managed under SSH keys). `404` for a site not on our own servers.
    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        body (AddSiteFtpUserKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFtpUserKey
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            ftp_user_id=ftp_user_id,
            client=client,
            body=body,
        )
    ).parsed
