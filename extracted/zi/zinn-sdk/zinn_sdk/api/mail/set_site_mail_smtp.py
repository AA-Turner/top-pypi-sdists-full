from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_mail_smtp import SiteMailSmtp
from ...models.site_mail_smtp_update import SiteMailSmtpUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteMailSmtpUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/mail-smtp".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteMailSmtp | None:
    if response.status_code == 200:
        response_200 = SiteMailSmtp.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMailSmtp]:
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
    body: SiteMailSmtpUpdate,
) -> Response[Error | SiteMailSmtp]:
    """Save (and prove) the site's own SMTP server.

     Saves the settings — the password goes to the secret store and is write-only; omit it to keep the
    stored one (required the first time) — then proves the server FROM THE SITE'S SERVER, as the site
    (encrypted connection + login, nothing sent). Only a successful proof switches the site's mail to
    it; otherwise the site keeps sending through our relay and `status` is `failing` with the reason.
    Ports 587/2525 (STARTTLS), 465 (SSL/TLS) or 25. Requires `mail.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMailSmtpUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSmtp]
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
    body: SiteMailSmtpUpdate,
) -> Error | SiteMailSmtp | None:
    """Save (and prove) the site's own SMTP server.

     Saves the settings — the password goes to the secret store and is write-only; omit it to keep the
    stored one (required the first time) — then proves the server FROM THE SITE'S SERVER, as the site
    (encrypted connection + login, nothing sent). Only a successful proof switches the site's mail to
    it; otherwise the site keeps sending through our relay and `status` is `failing` with the reason.
    Ports 587/2525 (STARTTLS), 465 (SSL/TLS) or 25. Requires `mail.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMailSmtpUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSmtp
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
    body: SiteMailSmtpUpdate,
) -> Response[Error | SiteMailSmtp]:
    """Save (and prove) the site's own SMTP server.

     Saves the settings — the password goes to the secret store and is write-only; omit it to keep the
    stored one (required the first time) — then proves the server FROM THE SITE'S SERVER, as the site
    (encrypted connection + login, nothing sent). Only a successful proof switches the site's mail to
    it; otherwise the site keeps sending through our relay and `status` is `failing` with the reason.
    Ports 587/2525 (STARTTLS), 465 (SSL/TLS) or 25. Requires `mail.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMailSmtpUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSmtp]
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
    body: SiteMailSmtpUpdate,
) -> Error | SiteMailSmtp | None:
    """Save (and prove) the site's own SMTP server.

     Saves the settings — the password goes to the secret store and is write-only; omit it to keep the
    stored one (required the first time) — then proves the server FROM THE SITE'S SERVER, as the site
    (encrypted connection + login, nothing sent). Only a successful proof switches the site's mail to
    it; otherwise the site keeps sending through our relay and `status` is `failing` with the reason.
    Ports 587/2525 (STARTTLS), 465 (SSL/TLS) or 25. Requires `mail.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMailSmtpUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSmtp
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
