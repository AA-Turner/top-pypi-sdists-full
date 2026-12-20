from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_mail_sender_switch import SiteMailSenderSwitch
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/mail-sender".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMailSenderSwitch | None:
    if response.status_code == 200:
        response_200 = SiteMailSenderSwitch.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMailSenderSwitch]:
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
) -> Response[Error | SiteMailSenderSwitch]:
    """Which domain the site's website mail is sent as.

     A site whose domain sits in a DNS zone we serve sends its website mail as its OWN domain, through a
    send-only name `sitemail.<domain>` that we ADD to the zone (never over a record already there) and
    use only while its DKIM key verifies; otherwise, and for every other site, mail is sent as the
    platform sending domain. `own_domain_sending` is the customer's switch (on by default).
    `sender_domain` is the domain the mail leaves as now and `mode` is `own`, `platform` or `byo` (their
    own SMTP server); both are empty before the site's first mail set-up. Requires `mail.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSenderSwitch]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMailSenderSwitch | None:
    """Which domain the site's website mail is sent as.

     A site whose domain sits in a DNS zone we serve sends its website mail as its OWN domain, through a
    send-only name `sitemail.<domain>` that we ADD to the zone (never over a record already there) and
    use only while its DKIM key verifies; otherwise, and for every other site, mail is sent as the
    platform sending domain. `own_domain_sending` is the customer's switch (on by default).
    `sender_domain` is the domain the mail leaves as now and `mode` is `own`, `platform` or `byo` (their
    own SMTP server); both are empty before the site's first mail set-up. Requires `mail.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSenderSwitch
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMailSenderSwitch]:
    """Which domain the site's website mail is sent as.

     A site whose domain sits in a DNS zone we serve sends its website mail as its OWN domain, through a
    send-only name `sitemail.<domain>` that we ADD to the zone (never over a record already there) and
    use only while its DKIM key verifies; otherwise, and for every other site, mail is sent as the
    platform sending domain. `own_domain_sending` is the customer's switch (on by default).
    `sender_domain` is the domain the mail leaves as now and `mode` is `own`, `platform` or `byo` (their
    own SMTP server); both are empty before the site's first mail set-up. Requires `mail.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSenderSwitch]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMailSenderSwitch | None:
    """Which domain the site's website mail is sent as.

     A site whose domain sits in a DNS zone we serve sends its website mail as its OWN domain, through a
    send-only name `sitemail.<domain>` that we ADD to the zone (never over a record already there) and
    use only while its DKIM key verifies; otherwise, and for every other site, mail is sent as the
    platform sending domain. `own_domain_sending` is the customer's switch (on by default).
    `sender_domain` is the domain the mail leaves as now and `mode` is `own`, `platform` or `byo` (their
    own SMTP server); both are empty before the site's first mail set-up. Requires `mail.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSenderSwitch
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
