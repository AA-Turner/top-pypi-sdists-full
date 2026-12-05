from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    ftp_user_id: str,
    handle: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/ftp-users/{ftp_user_id}/keys/{handle}".format(
            site_id=quote(str(site_id), safe=""),
            ftp_user_id=quote(str(ftp_user_id), safe=""),
            handle=quote(str(handle), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    ftp_user_id: str,
    handle: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove one key from a site's SFTP login.

     Withdraws one key at once; whoever connected with it can no longer sign in. The login's LAST key is
    refused `422`: removing it is switching SFTP off (`deleteSiteFtpUser`). `422` for a handle that is
    not on the site. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        handle (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        ftp_user_id=ftp_user_id,
        handle=handle,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    ftp_user_id: str,
    handle: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove one key from a site's SFTP login.

     Withdraws one key at once; whoever connected with it can no longer sign in. The login's LAST key is
    refused `422`: removing it is switching SFTP off (`deleteSiteFtpUser`). `422` for a handle that is
    not on the site. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        handle (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_id=site_id,
        ftp_user_id=ftp_user_id,
        handle=handle,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    ftp_user_id: str,
    handle: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove one key from a site's SFTP login.

     Withdraws one key at once; whoever connected with it can no longer sign in. The login's LAST key is
    refused `422`: removing it is switching SFTP off (`deleteSiteFtpUser`). `422` for a handle that is
    not on the site. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        handle (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        ftp_user_id=ftp_user_id,
        handle=handle,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    ftp_user_id: str,
    handle: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove one key from a site's SFTP login.

     Withdraws one key at once; whoever connected with it can no longer sign in. The login's LAST key is
    refused `422`: removing it is switching SFTP off (`deleteSiteFtpUser`). `422` for a handle that is
    not on the site. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ftp_user_id (str):
        handle (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            ftp_user_id=ftp_user_id,
            handle=handle,
            client=client,
        )
    ).parsed
