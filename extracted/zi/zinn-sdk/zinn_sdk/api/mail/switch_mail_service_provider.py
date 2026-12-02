from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_provider_switch import MailProviderSwitch
from ...models.mail_service import MailService
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
    *,
    body: MailProviderSwitch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/services/{mail_service_id}/provider".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailService | None:
    if response.status_code == 200:
        response_200 = MailService.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | MailService]:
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
    body: MailProviderSwitch,
) -> Response[Error | MailService]:
    """Move a domain's email to a different provider.

     Repoints this domain at another mail provider — our own email, Google Workspace or Microsoft 365 —
    and, when moving **away from ours**, destroys the mailboxes we were hosting for it.

    ⛔ **Not the same as `DELETE`, and the difference is the post-condition.** A delete ends with no mail
    service at all; a switch ends with a **live** one on the new provider, publishing that provider's
    records. Using the delete for this would leave the domain with no email a moment after the customer
    chose some.

    **The order is the safety property:** the DNS records are repointed FIRST, and the mailboxes
    destroyed second. The reverse loses mail — between a destroy and a repoint the MX still names
    mailboxes that no longer exist, and everything sent in that window bounces. Doing it this way costs
    a brief period in which both could receive, which is the harmless failure.

    `confirm_fqdn` — the domain typed back — is **required when the switch destroys mailboxes we run**,
    and ignored otherwise. Owner ruling 2026-08-14: type the domain, no grace period. The mailboxes and
    their contents are gone at the vendor the moment this runs.

    ⛔ `422`, writing nothing and changing nothing, when the domain's DNS is managed by an external app
    (`dns_managed_externally` on the platform domain, docs/845 §9).

    Switching to the provider a domain is already on is a no-op that returns the service, so a retry is
    idempotent. Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailProviderSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailService]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailProviderSwitch,
) -> Error | MailService | None:
    """Move a domain's email to a different provider.

     Repoints this domain at another mail provider — our own email, Google Workspace or Microsoft 365 —
    and, when moving **away from ours**, destroys the mailboxes we were hosting for it.

    ⛔ **Not the same as `DELETE`, and the difference is the post-condition.** A delete ends with no mail
    service at all; a switch ends with a **live** one on the new provider, publishing that provider's
    records. Using the delete for this would leave the domain with no email a moment after the customer
    chose some.

    **The order is the safety property:** the DNS records are repointed FIRST, and the mailboxes
    destroyed second. The reverse loses mail — between a destroy and a repoint the MX still names
    mailboxes that no longer exist, and everything sent in that window bounces. Doing it this way costs
    a brief period in which both could receive, which is the harmless failure.

    `confirm_fqdn` — the domain typed back — is **required when the switch destroys mailboxes we run**,
    and ignored otherwise. Owner ruling 2026-08-14: type the domain, no grace period. The mailboxes and
    their contents are gone at the vendor the moment this runs.

    ⛔ `422`, writing nothing and changing nothing, when the domain's DNS is managed by an external app
    (`dns_managed_externally` on the platform domain, docs/845 §9).

    Switching to the provider a domain is already on is a no-op that returns the service, so a retry is
    idempotent. Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailProviderSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailService
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailProviderSwitch,
) -> Response[Error | MailService]:
    """Move a domain's email to a different provider.

     Repoints this domain at another mail provider — our own email, Google Workspace or Microsoft 365 —
    and, when moving **away from ours**, destroys the mailboxes we were hosting for it.

    ⛔ **Not the same as `DELETE`, and the difference is the post-condition.** A delete ends with no mail
    service at all; a switch ends with a **live** one on the new provider, publishing that provider's
    records. Using the delete for this would leave the domain with no email a moment after the customer
    chose some.

    **The order is the safety property:** the DNS records are repointed FIRST, and the mailboxes
    destroyed second. The reverse loses mail — between a destroy and a repoint the MX still names
    mailboxes that no longer exist, and everything sent in that window bounces. Doing it this way costs
    a brief period in which both could receive, which is the harmless failure.

    `confirm_fqdn` — the domain typed back — is **required when the switch destroys mailboxes we run**,
    and ignored otherwise. Owner ruling 2026-08-14: type the domain, no grace period. The mailboxes and
    their contents are gone at the vendor the moment this runs.

    ⛔ `422`, writing nothing and changing nothing, when the domain's DNS is managed by an external app
    (`dns_managed_externally` on the platform domain, docs/845 §9).

    Switching to the provider a domain is already on is a no-op that returns the service, so a retry is
    idempotent. Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailProviderSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailService]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailProviderSwitch,
) -> Error | MailService | None:
    """Move a domain's email to a different provider.

     Repoints this domain at another mail provider — our own email, Google Workspace or Microsoft 365 —
    and, when moving **away from ours**, destroys the mailboxes we were hosting for it.

    ⛔ **Not the same as `DELETE`, and the difference is the post-condition.** A delete ends with no mail
    service at all; a switch ends with a **live** one on the new provider, publishing that provider's
    records. Using the delete for this would leave the domain with no email a moment after the customer
    chose some.

    **The order is the safety property:** the DNS records are repointed FIRST, and the mailboxes
    destroyed second. The reverse loses mail — between a destroy and a repoint the MX still names
    mailboxes that no longer exist, and everything sent in that window bounces. Doing it this way costs
    a brief period in which both could receive, which is the harmless failure.

    `confirm_fqdn` — the domain typed back — is **required when the switch destroys mailboxes we run**,
    and ignored otherwise. Owner ruling 2026-08-14: type the domain, no grace period. The mailboxes and
    their contents are gone at the vendor the moment this runs.

    ⛔ `422`, writing nothing and changing nothing, when the domain's DNS is managed by an external app
    (`dns_managed_externally` on the platform domain, docs/845 §9).

    Switching to the provider a domain is already on is a no-op that returns the service, so a retry is
    idempotent. Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailProviderSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailService
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
            body=body,
        )
    ).parsed
