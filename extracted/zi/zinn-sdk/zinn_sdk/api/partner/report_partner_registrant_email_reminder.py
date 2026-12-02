from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_registrant_reminder import PartnerRegistrantReminder
from ...models.partner_registrant_reminder_recorded import PartnerRegistrantReminderRecorded
from ...types import Response


def _get_kwargs(
    external_id: str,
    *,
    body: PartnerRegistrantReminder,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/registrant-email-reminders".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerRegistrantReminderRecorded | None:
    if response.status_code == 201:
        response_201 = PartnerRegistrantReminderRecorded.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PartnerRegistrantReminderRecorded]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerRegistrantReminder,
) -> Response[Error | PartnerRegistrantReminderRecorded]:
    """Report a reminder you sent your customer about an unconfirmed registrant e-mail.

     When a customer's registrant e-mail is unconfirmed at the registrar you receive a
    `domain.registrant_email_flagged` event on `/v1/partner/events` carrying `registrant_email`,
    `deadline_at` (when the registry suspends the names), `suspended`, `domain_count` and `domains`.
    Remind your customer, then report each reminder here so our staff can see that it went, and when —
    rather than assume it. Recorded, never sent on to the customer. When every listed name reads
    verified at the registrar you receive `domain.registrant_email_confirmed` (same fields) once: stop
    reminding. Requires `partner.domains`.

    Args:
        external_id (str):
        body (PartnerRegistrantReminder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerRegistrantReminderRecorded]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerRegistrantReminder,
) -> Error | PartnerRegistrantReminderRecorded | None:
    """Report a reminder you sent your customer about an unconfirmed registrant e-mail.

     When a customer's registrant e-mail is unconfirmed at the registrar you receive a
    `domain.registrant_email_flagged` event on `/v1/partner/events` carrying `registrant_email`,
    `deadline_at` (when the registry suspends the names), `suspended`, `domain_count` and `domains`.
    Remind your customer, then report each reminder here so our staff can see that it went, and when —
    rather than assume it. Recorded, never sent on to the customer. When every listed name reads
    verified at the registrar you receive `domain.registrant_email_confirmed` (same fields) once: stop
    reminding. Requires `partner.domains`.

    Args:
        external_id (str):
        body (PartnerRegistrantReminder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerRegistrantReminderRecorded
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerRegistrantReminder,
) -> Response[Error | PartnerRegistrantReminderRecorded]:
    """Report a reminder you sent your customer about an unconfirmed registrant e-mail.

     When a customer's registrant e-mail is unconfirmed at the registrar you receive a
    `domain.registrant_email_flagged` event on `/v1/partner/events` carrying `registrant_email`,
    `deadline_at` (when the registry suspends the names), `suspended`, `domain_count` and `domains`.
    Remind your customer, then report each reminder here so our staff can see that it went, and when —
    rather than assume it. Recorded, never sent on to the customer. When every listed name reads
    verified at the registrar you receive `domain.registrant_email_confirmed` (same fields) once: stop
    reminding. Requires `partner.domains`.

    Args:
        external_id (str):
        body (PartnerRegistrantReminder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerRegistrantReminderRecorded]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerRegistrantReminder,
) -> Error | PartnerRegistrantReminderRecorded | None:
    """Report a reminder you sent your customer about an unconfirmed registrant e-mail.

     When a customer's registrant e-mail is unconfirmed at the registrar you receive a
    `domain.registrant_email_flagged` event on `/v1/partner/events` carrying `registrant_email`,
    `deadline_at` (when the registry suspends the names), `suspended`, `domain_count` and `domains`.
    Remind your customer, then report each reminder here so our staff can see that it went, and when —
    rather than assume it. Recorded, never sent on to the customer. When every listed name reads
    verified at the registrar you receive `domain.registrant_email_confirmed` (same fields) once: stop
    reminding. Requires `partner.domains`.

    Args:
        external_id (str):
        body (PartnerRegistrantReminder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerRegistrantReminderRecorded
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            body=body,
        )
    ).parsed
