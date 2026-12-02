from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_transfer import SiteTransfer
from ...types import Response


def _get_kwargs(
    transfer_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/transfers/{transfer_id}/accept".format(
            transfer_id=quote(str(transfer_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteTransfer | None:
    if response.status_code == 200:
        response_200 = SiteTransfer.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SiteTransfer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTransfer]:
    """Accept an incoming site transfer.

     Takes ownership of the site. **This is the moment everything moves**, in one database transaction:
    the site, its subscription and paid term, its backups, links, CDN and edge bindings, security
    posture, placement and — when the offer included the domain — the registration, its DNS and its
    mail. Traffic, resource and vitals samples, support tickets, abuse reports and paid add-ons stay
    with the previous owner, because they are that party's record rather than a property of the site.

    Two references into the previous owner's own accounts are **detached** on the way: the site's
    CDN/edge `connection` and the domain's registrar credential. Carried across, the new owner would be
    operating a stranger's provider account.

    Mailbox passwords do **not** travel — they are vendor-side and are not ours to hand over. The new
    owner resets each one from the mail panel.

    The guard runs again here, on both organizations, and `422` refuses with the reasons. Addressable
    only by the **receiving** organization: a sender cannot accept their own offer. `409` when the offer
    was already decided. Requires `sites.view` **and** `sites.transfer`.

    Args:
        transfer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransfer]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTransfer | None:
    """Accept an incoming site transfer.

     Takes ownership of the site. **This is the moment everything moves**, in one database transaction:
    the site, its subscription and paid term, its backups, links, CDN and edge bindings, security
    posture, placement and — when the offer included the domain — the registration, its DNS and its
    mail. Traffic, resource and vitals samples, support tickets, abuse reports and paid add-ons stay
    with the previous owner, because they are that party's record rather than a property of the site.

    Two references into the previous owner's own accounts are **detached** on the way: the site's
    CDN/edge `connection` and the domain's registrar credential. Carried across, the new owner would be
    operating a stranger's provider account.

    Mailbox passwords do **not** travel — they are vendor-side and are not ours to hand over. The new
    owner resets each one from the mail panel.

    The guard runs again here, on both organizations, and `422` refuses with the reasons. Addressable
    only by the **receiving** organization: a sender cannot accept their own offer. `409` when the offer
    was already decided. Requires `sites.view` **and** `sites.transfer`.

    Args:
        transfer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransfer
    """

    return sync_detailed(
        transfer_id=transfer_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTransfer]:
    """Accept an incoming site transfer.

     Takes ownership of the site. **This is the moment everything moves**, in one database transaction:
    the site, its subscription and paid term, its backups, links, CDN and edge bindings, security
    posture, placement and — when the offer included the domain — the registration, its DNS and its
    mail. Traffic, resource and vitals samples, support tickets, abuse reports and paid add-ons stay
    with the previous owner, because they are that party's record rather than a property of the site.

    Two references into the previous owner's own accounts are **detached** on the way: the site's
    CDN/edge `connection` and the domain's registrar credential. Carried across, the new owner would be
    operating a stranger's provider account.

    Mailbox passwords do **not** travel — they are vendor-side and are not ours to hand over. The new
    owner resets each one from the mail panel.

    The guard runs again here, on both organizations, and `422` refuses with the reasons. Addressable
    only by the **receiving** organization: a sender cannot accept their own offer. `409` when the offer
    was already decided. Requires `sites.view` **and** `sites.transfer`.

    Args:
        transfer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransfer]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTransfer | None:
    """Accept an incoming site transfer.

     Takes ownership of the site. **This is the moment everything moves**, in one database transaction:
    the site, its subscription and paid term, its backups, links, CDN and edge bindings, security
    posture, placement and — when the offer included the domain — the registration, its DNS and its
    mail. Traffic, resource and vitals samples, support tickets, abuse reports and paid add-ons stay
    with the previous owner, because they are that party's record rather than a property of the site.

    Two references into the previous owner's own accounts are **detached** on the way: the site's
    CDN/edge `connection` and the domain's registrar credential. Carried across, the new owner would be
    operating a stranger's provider account.

    Mailbox passwords do **not** travel — they are vendor-side and are not ours to hand over. The new
    owner resets each one from the mail panel.

    The guard runs again here, on both organizations, and `422` refuses with the reasons. Addressable
    only by the **receiving** organization: a sender cannot accept their own offer. `409` when the offer
    was already decided. Requires `sites.view` **and** `sites.transfer`.

    Args:
        transfer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransfer
    """

    return (
        await asyncio_detailed(
            transfer_id=transfer_id,
            client=client,
        )
    ).parsed
