from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_dns_records import MailDnsRecords
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/services/{mail_service_id}/dns-records".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailDnsRecords | None:
    if response.status_code == 200:
        response_200 = MailDnsRecords.from_dict(response.json())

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
) -> Response[Error | MailDnsRecords]:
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
) -> Response[Error | MailDnsRecords]:
    """Every DNS record this domain needs for email, each checked live.

     The exact records (type, host, value, priority) the domain needs for its email provider - MX, SPF,
    DKIM, DMARC and the mail-app discovery records - from the same preset the provisioning publishes, so
    what is shown is what would be written. Each record carries a live `status` asked of the domain's
    OWN nameservers: `ok`, `missing`, `different` (with what was `found` instead) or `unknown` when the
    nameservers could not be asked (never shown as ok or missing). `dns_hosted` says whether we publish
    them (`ours`) or the customer adds them at their DNS provider (`external`). The support AI reads the
    same list. `422` for our own mail under a white label, as the connection settings are. Requires
    `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDnsRecords]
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
) -> Error | MailDnsRecords | None:
    """Every DNS record this domain needs for email, each checked live.

     The exact records (type, host, value, priority) the domain needs for its email provider - MX, SPF,
    DKIM, DMARC and the mail-app discovery records - from the same preset the provisioning publishes, so
    what is shown is what would be written. Each record carries a live `status` asked of the domain's
    OWN nameservers: `ok`, `missing`, `different` (with what was `found` instead) or `unknown` when the
    nameservers could not be asked (never shown as ok or missing). `dns_hosted` says whether we publish
    them (`ours`) or the customer adds them at their DNS provider (`external`). The support AI reads the
    same list. `422` for our own mail under a white label, as the connection settings are. Requires
    `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDnsRecords
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailDnsRecords]:
    """Every DNS record this domain needs for email, each checked live.

     The exact records (type, host, value, priority) the domain needs for its email provider - MX, SPF,
    DKIM, DMARC and the mail-app discovery records - from the same preset the provisioning publishes, so
    what is shown is what would be written. Each record carries a live `status` asked of the domain's
    OWN nameservers: `ok`, `missing`, `different` (with what was `found` instead) or `unknown` when the
    nameservers could not be asked (never shown as ok or missing). `dns_hosted` says whether we publish
    them (`ours`) or the customer adds them at their DNS provider (`external`). The support AI reads the
    same list. `422` for our own mail under a white label, as the connection settings are. Requires
    `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDnsRecords]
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
) -> Error | MailDnsRecords | None:
    """Every DNS record this domain needs for email, each checked live.

     The exact records (type, host, value, priority) the domain needs for its email provider - MX, SPF,
    DKIM, DMARC and the mail-app discovery records - from the same preset the provisioning publishes, so
    what is shown is what would be written. Each record carries a live `status` asked of the domain's
    OWN nameservers: `ok`, `missing`, `different` (with what was `found` instead) or `unknown` when the
    nameservers could not be asked (never shown as ok or missing). `dns_hosted` says whether we publish
    them (`ours`) or the customer adds them at their DNS provider (`external`). The support AI reads the
    same list. `422` for our own mail under a white label, as the connection settings are. Requires
    `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDnsRecords
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
        )
    ).parsed
