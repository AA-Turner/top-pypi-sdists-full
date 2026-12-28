from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.nameservers import Nameservers
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    *,
    body: Nameservers,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/domains/{domain_id}/nameservers".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Nameservers | None:
    if response.status_code == 200:
        response_200 = Nameservers.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Nameservers]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: Nameservers,
) -> Response[Error | Nameservers]:
    """Set a domain's nameservers.

     Re-delegates the domain via its registrar. Requires `domains.dns.manage`. Only a domain registered
    with us can be re-delegated here (a connected/BYO domain's nameservers live at the customer's own
    registrar) — otherwise a 409. The new nameservers are asked for the domain first: when they answer
    for the zone (SOA) but publish no address at the apex (no A, AAAA or CNAME), the move would take the
    domain dark, so it is refused with a 409 `refusal.dns.nameserversPublishNoApex` naming what is
    missing. Send `force: true` to move anyway. A nameserver set that cannot be asked yet (a zone not
    active) is not refused. The mail records are compared too: when the domain has MX or SPF records
    today and a new nameserver does not publish them (or DMARC), the change is refused with a 409
    `refusal.dns.nameserversLoseMail` naming them; when they cannot be read, with
    `refusal.dns.nameserversMailUnchecked`. Send `confirm_mail_loss: true` to go on; the yes is written
    to the activity log.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (Nameservers):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Nameservers]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: Nameservers,
) -> Error | Nameservers | None:
    """Set a domain's nameservers.

     Re-delegates the domain via its registrar. Requires `domains.dns.manage`. Only a domain registered
    with us can be re-delegated here (a connected/BYO domain's nameservers live at the customer's own
    registrar) — otherwise a 409. The new nameservers are asked for the domain first: when they answer
    for the zone (SOA) but publish no address at the apex (no A, AAAA or CNAME), the move would take the
    domain dark, so it is refused with a 409 `refusal.dns.nameserversPublishNoApex` naming what is
    missing. Send `force: true` to move anyway. A nameserver set that cannot be asked yet (a zone not
    active) is not refused. The mail records are compared too: when the domain has MX or SPF records
    today and a new nameserver does not publish them (or DMARC), the change is refused with a 409
    `refusal.dns.nameserversLoseMail` naming them; when they cannot be read, with
    `refusal.dns.nameserversMailUnchecked`. Send `confirm_mail_loss: true` to go on; the yes is written
    to the activity log.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (Nameservers):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Nameservers
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: Nameservers,
) -> Response[Error | Nameservers]:
    """Set a domain's nameservers.

     Re-delegates the domain via its registrar. Requires `domains.dns.manage`. Only a domain registered
    with us can be re-delegated here (a connected/BYO domain's nameservers live at the customer's own
    registrar) — otherwise a 409. The new nameservers are asked for the domain first: when they answer
    for the zone (SOA) but publish no address at the apex (no A, AAAA or CNAME), the move would take the
    domain dark, so it is refused with a 409 `refusal.dns.nameserversPublishNoApex` naming what is
    missing. Send `force: true` to move anyway. A nameserver set that cannot be asked yet (a zone not
    active) is not refused. The mail records are compared too: when the domain has MX or SPF records
    today and a new nameserver does not publish them (or DMARC), the change is refused with a 409
    `refusal.dns.nameserversLoseMail` naming them; when they cannot be read, with
    `refusal.dns.nameserversMailUnchecked`. Send `confirm_mail_loss: true` to go on; the yes is written
    to the activity log.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (Nameservers):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Nameservers]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: Nameservers,
) -> Error | Nameservers | None:
    """Set a domain's nameservers.

     Re-delegates the domain via its registrar. Requires `domains.dns.manage`. Only a domain registered
    with us can be re-delegated here (a connected/BYO domain's nameservers live at the customer's own
    registrar) — otherwise a 409. The new nameservers are asked for the domain first: when they answer
    for the zone (SOA) but publish no address at the apex (no A, AAAA or CNAME), the move would take the
    domain dark, so it is refused with a 409 `refusal.dns.nameserversPublishNoApex` naming what is
    missing. Send `force: true` to move anyway. A nameserver set that cannot be asked yet (a zone not
    active) is not refused. The mail records are compared too: when the domain has MX or SPF records
    today and a new nameserver does not publish them (or DMARC), the change is refused with a 409
    `refusal.dns.nameserversLoseMail` naming them; when they cannot be read, with
    `refusal.dns.nameserversMailUnchecked`. Send `confirm_mail_loss: true` to go on; the yes is written
    to the activity log.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (Nameservers):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Nameservers
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
