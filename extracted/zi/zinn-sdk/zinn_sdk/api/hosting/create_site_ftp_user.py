from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_site_ftp_user_body import CreateSiteFtpUserBody
from ...models.error import Error
from ...models.site_ftp_user import SiteFtpUser
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CreateSiteFtpUserBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/ftp-users".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteFtpUser | None:
    if response.status_code == 201:
        response_201 = SiteFtpUser.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteFtpUser]:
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
    body: CreateSiteFtpUserBody,
) -> Response[Error | SiteFtpUser]:
    """Create an FTP account on a site.

     Adds an account confined to one directory of the package or, on a site that runs on our own servers,
    switches SFTP on for the site's own account.

    **How it signs in depends on where the site runs, and `SiteFtpUserList.credential` says which.** A
    vendor package takes a `password` the caller chooses. Our own servers are **key-only**: send
    `public_key` (one OpenSSH public-key line) and no password — those servers refuse password
    authentication outright. The credential a site does not take is refused `422` with a sentence rather
    than silently ignored, and so is a private key pasted where the public one belongs. On our own
    servers a plan that includes SSH is refused `422` as well: SFTP already comes with its SSH keys, and
    an SFTP-only login would replace that shell.

    The **caller supplies the credential** and it travels in the request only: it is never echoed in the
    response, never written to our records and never logged. That is the opposite of
    `createSiteDatabase`, and deliberately so — an FTP credential is a long-lived one a deployment
    pipeline will hold, so the person who owns that pipeline supplies it.

    The effective ceiling is applied **before** the vendor is called: a package type that does not
    permit extra accounts, and a customer who has used the last of their allowance, are both refused
    `422` with a sentence they can act on. A username the package already carries is refused `409` — the
    vendor namespaces usernames per package, so this collides with the customer's own accounts, not with
    anyone else's.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteFtpUserBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFtpUser]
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
    body: CreateSiteFtpUserBody,
) -> Error | SiteFtpUser | None:
    """Create an FTP account on a site.

     Adds an account confined to one directory of the package or, on a site that runs on our own servers,
    switches SFTP on for the site's own account.

    **How it signs in depends on where the site runs, and `SiteFtpUserList.credential` says which.** A
    vendor package takes a `password` the caller chooses. Our own servers are **key-only**: send
    `public_key` (one OpenSSH public-key line) and no password — those servers refuse password
    authentication outright. The credential a site does not take is refused `422` with a sentence rather
    than silently ignored, and so is a private key pasted where the public one belongs. On our own
    servers a plan that includes SSH is refused `422` as well: SFTP already comes with its SSH keys, and
    an SFTP-only login would replace that shell.

    The **caller supplies the credential** and it travels in the request only: it is never echoed in the
    response, never written to our records and never logged. That is the opposite of
    `createSiteDatabase`, and deliberately so — an FTP credential is a long-lived one a deployment
    pipeline will hold, so the person who owns that pipeline supplies it.

    The effective ceiling is applied **before** the vendor is called: a package type that does not
    permit extra accounts, and a customer who has used the last of their allowance, are both refused
    `422` with a sentence they can act on. A username the package already carries is refused `409` — the
    vendor namespaces usernames per package, so this collides with the customer's own accounts, not with
    anyone else's.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteFtpUserBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFtpUser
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
    body: CreateSiteFtpUserBody,
) -> Response[Error | SiteFtpUser]:
    """Create an FTP account on a site.

     Adds an account confined to one directory of the package or, on a site that runs on our own servers,
    switches SFTP on for the site's own account.

    **How it signs in depends on where the site runs, and `SiteFtpUserList.credential` says which.** A
    vendor package takes a `password` the caller chooses. Our own servers are **key-only**: send
    `public_key` (one OpenSSH public-key line) and no password — those servers refuse password
    authentication outright. The credential a site does not take is refused `422` with a sentence rather
    than silently ignored, and so is a private key pasted where the public one belongs. On our own
    servers a plan that includes SSH is refused `422` as well: SFTP already comes with its SSH keys, and
    an SFTP-only login would replace that shell.

    The **caller supplies the credential** and it travels in the request only: it is never echoed in the
    response, never written to our records and never logged. That is the opposite of
    `createSiteDatabase`, and deliberately so — an FTP credential is a long-lived one a deployment
    pipeline will hold, so the person who owns that pipeline supplies it.

    The effective ceiling is applied **before** the vendor is called: a package type that does not
    permit extra accounts, and a customer who has used the last of their allowance, are both refused
    `422` with a sentence they can act on. A username the package already carries is refused `409` — the
    vendor namespaces usernames per package, so this collides with the customer's own accounts, not with
    anyone else's.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteFtpUserBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFtpUser]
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
    body: CreateSiteFtpUserBody,
) -> Error | SiteFtpUser | None:
    """Create an FTP account on a site.

     Adds an account confined to one directory of the package or, on a site that runs on our own servers,
    switches SFTP on for the site's own account.

    **How it signs in depends on where the site runs, and `SiteFtpUserList.credential` says which.** A
    vendor package takes a `password` the caller chooses. Our own servers are **key-only**: send
    `public_key` (one OpenSSH public-key line) and no password — those servers refuse password
    authentication outright. The credential a site does not take is refused `422` with a sentence rather
    than silently ignored, and so is a private key pasted where the public one belongs. On our own
    servers a plan that includes SSH is refused `422` as well: SFTP already comes with its SSH keys, and
    an SFTP-only login would replace that shell.

    The **caller supplies the credential** and it travels in the request only: it is never echoed in the
    response, never written to our records and never logged. That is the opposite of
    `createSiteDatabase`, and deliberately so — an FTP credential is a long-lived one a deployment
    pipeline will hold, so the person who owns that pipeline supplies it.

    The effective ceiling is applied **before** the vendor is called: a package type that does not
    permit extra accounts, and a customer who has used the last of their allowance, are both refused
    `422` with a sentence they can act on. A username the package already carries is refused `409` — the
    vendor namespaces usernames per package, so this collides with the customer's own accounts, not with
    anyone else's.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteFtpUserBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFtpUser
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
