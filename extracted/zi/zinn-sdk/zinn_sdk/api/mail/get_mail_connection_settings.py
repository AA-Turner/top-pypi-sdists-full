from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_connection_settings import MailConnectionSettings
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/services/{mail_service_id}/connection-settings".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailConnectionSettings | None:
    if response.status_code == 200:
        response_200 = MailConnectionSettings.from_dict(response.json())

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
) -> Response[Error | MailConnectionSettings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailConnectionSettings]:
    """IMAP and SMTP settings for a mail client.

     The hostnames and ports a customer types into Apple Mail, Outlook or a phone. For Zinn®'s own email
    these are **our** hostnames — an environment that has not been given them returns `503` rather than
    inventing names or naming the backend. When the domain's mail runs on the customer's OWN managed
    server, both hosts are that server's `mail.<domain>` (IMAP 993 SSL/TLS, SMTP 587 STARTTLS), the host
    its MX, A and SRV records publish. For a `custom` provider they are the declared ones, and a
    declaration with no client hostnames is a `422` that says to ask the provider rather than an
    invented name. A `zinn` service under a white-label account is also `422`: our hostnames must not
    reach a reseller's client (W40-MAIL). Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailConnectionSettings]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailConnectionSettings | None:
    """IMAP and SMTP settings for a mail client.

     The hostnames and ports a customer types into Apple Mail, Outlook or a phone. For Zinn®'s own email
    these are **our** hostnames — an environment that has not been given them returns `503` rather than
    inventing names or naming the backend. When the domain's mail runs on the customer's OWN managed
    server, both hosts are that server's `mail.<domain>` (IMAP 993 SSL/TLS, SMTP 587 STARTTLS), the host
    its MX, A and SRV records publish. For a `custom` provider they are the declared ones, and a
    declaration with no client hostnames is a `422` that says to ask the provider rather than an
    invented name. A `zinn` service under a white-label account is also `422`: our hostnames must not
    reach a reseller's client (W40-MAIL). Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailConnectionSettings
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailConnectionSettings]:
    """IMAP and SMTP settings for a mail client.

     The hostnames and ports a customer types into Apple Mail, Outlook or a phone. For Zinn®'s own email
    these are **our** hostnames — an environment that has not been given them returns `503` rather than
    inventing names or naming the backend. When the domain's mail runs on the customer's OWN managed
    server, both hosts are that server's `mail.<domain>` (IMAP 993 SSL/TLS, SMTP 587 STARTTLS), the host
    its MX, A and SRV records publish. For a `custom` provider they are the declared ones, and a
    declaration with no client hostnames is a `422` that says to ask the provider rather than an
    invented name. A `zinn` service under a white-label account is also `422`: our hostnames must not
    reach a reseller's client (W40-MAIL). Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailConnectionSettings]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailConnectionSettings | None:
    """IMAP and SMTP settings for a mail client.

     The hostnames and ports a customer types into Apple Mail, Outlook or a phone. For Zinn®'s own email
    these are **our** hostnames — an environment that has not been given them returns `503` rather than
    inventing names or naming the backend. When the domain's mail runs on the customer's OWN managed
    server, both hosts are that server's `mail.<domain>` (IMAP 993 SSL/TLS, SMTP 587 STARTTLS), the host
    its MX, A and SRV records publish. For a `custom` provider they are the declared ones, and a
    declaration with no client hostnames is a `422` that says to ask the provider rather than an
    invented name. A `zinn` service under a white-label account is also `422`: our hostnames must not
    reach a reseller's client (W40-MAIL). Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailConnectionSettings
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
        )
    ).parsed
