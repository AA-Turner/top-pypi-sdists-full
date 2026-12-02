from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_deliverability_report import MailDeliverabilityReport
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/services/{mail_service_id}/deliverability/report".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailDeliverabilityReport | None:
    if response.status_code == 200:
        response_200 = MailDeliverabilityReport.from_dict(response.json())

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
) -> Response[Error | MailDeliverabilityReport]:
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
) -> Response[Error | MailDeliverabilityReport]:
    """DMARC results by day, the sending address's blocklist state and the hourly send meter.

     The deliverability report for one mail domain (P4-076). Free with every mailbox plan: no add-on and
    no entitlement, `mail.view` is the only requirement. `days` holds what the receivers' DMARC
    aggregate reports said about the domain over the last `window_days` days, as three separate counts
    (never folded into one pass rate, which would count a spoofer's rejected mail as a success).
    `sending_address` is the blocklist reading of the SHARED address this domain's mail leaves from:
    whether it is listed and on which public lists, never which address it is or anything about other
    customers. `sending` is the relay's own delivery outcomes for the current UTC clock hour per
    mailbox, against the relay's per-mailbox and per-domain hourly ceilings; it counts recipients at
    other providers, so it is an approximation of the relay's rolling hour and the relay is what
    refuses. `advice` is a list of stable codes, most urgent first. Reads stored rows only; no DNS or
    vendor call. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDeliverabilityReport]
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
) -> Error | MailDeliverabilityReport | None:
    """DMARC results by day, the sending address's blocklist state and the hourly send meter.

     The deliverability report for one mail domain (P4-076). Free with every mailbox plan: no add-on and
    no entitlement, `mail.view` is the only requirement. `days` holds what the receivers' DMARC
    aggregate reports said about the domain over the last `window_days` days, as three separate counts
    (never folded into one pass rate, which would count a spoofer's rejected mail as a success).
    `sending_address` is the blocklist reading of the SHARED address this domain's mail leaves from:
    whether it is listed and on which public lists, never which address it is or anything about other
    customers. `sending` is the relay's own delivery outcomes for the current UTC clock hour per
    mailbox, against the relay's per-mailbox and per-domain hourly ceilings; it counts recipients at
    other providers, so it is an approximation of the relay's rolling hour and the relay is what
    refuses. `advice` is a list of stable codes, most urgent first. Reads stored rows only; no DNS or
    vendor call. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDeliverabilityReport
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailDeliverabilityReport]:
    """DMARC results by day, the sending address's blocklist state and the hourly send meter.

     The deliverability report for one mail domain (P4-076). Free with every mailbox plan: no add-on and
    no entitlement, `mail.view` is the only requirement. `days` holds what the receivers' DMARC
    aggregate reports said about the domain over the last `window_days` days, as three separate counts
    (never folded into one pass rate, which would count a spoofer's rejected mail as a success).
    `sending_address` is the blocklist reading of the SHARED address this domain's mail leaves from:
    whether it is listed and on which public lists, never which address it is or anything about other
    customers. `sending` is the relay's own delivery outcomes for the current UTC clock hour per
    mailbox, against the relay's per-mailbox and per-domain hourly ceilings; it counts recipients at
    other providers, so it is an approximation of the relay's rolling hour and the relay is what
    refuses. `advice` is a list of stable codes, most urgent first. Reads stored rows only; no DNS or
    vendor call. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDeliverabilityReport]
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
) -> Error | MailDeliverabilityReport | None:
    """DMARC results by day, the sending address's blocklist state and the hourly send meter.

     The deliverability report for one mail domain (P4-076). Free with every mailbox plan: no add-on and
    no entitlement, `mail.view` is the only requirement. `days` holds what the receivers' DMARC
    aggregate reports said about the domain over the last `window_days` days, as three separate counts
    (never folded into one pass rate, which would count a spoofer's rejected mail as a success).
    `sending_address` is the blocklist reading of the SHARED address this domain's mail leaves from:
    whether it is listed and on which public lists, never which address it is or anything about other
    customers. `sending` is the relay's own delivery outcomes for the current UTC clock hour per
    mailbox, against the relay's per-mailbox and per-domain hourly ceilings; it counts recipients at
    other providers, so it is an approximation of the relay's rolling hour and the relay is what
    refuses. `advice` is a list of stable codes, most urgent first. Reads stored rows only; no DNS or
    vendor call. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDeliverabilityReport
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
        )
    ).parsed
