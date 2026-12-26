from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_contact_erased import EmailMarketingContactErased
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    contact_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/email-marketing/contacts/{contact_id}/erase".format(
            contact_id=quote(str(contact_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingContactErased | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingContactErased.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingContactErased | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingContactErased | Error]:
    """Erase one person's data, keeping only what stops them being mailed again.

     Gated on `email_marketing.manage`. Blanks the email, phone, language, attributes and ZeroBounce
    verdict; deletes list memberships, tags and flow enrolments; blanks the address and number on every
    delivery (a queued one is skipped) and empties consent evidence. KEPT: the address hash (so a later
    import or form finds the contact unsubscribed and never mails them) and the consent records. A
    subscribed contact becomes `unsubscribed`; bounced or complained stays. Idempotent. Audit action
    `email_marketing.contact.erase` (the id only, never the address).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactErased | Error]
    """

    kwargs = _get_kwargs(
        contact_id=contact_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingContactErased | Error | None:
    """Erase one person's data, keeping only what stops them being mailed again.

     Gated on `email_marketing.manage`. Blanks the email, phone, language, attributes and ZeroBounce
    verdict; deletes list memberships, tags and flow enrolments; blanks the address and number on every
    delivery (a queued one is skipped) and empties consent evidence. KEPT: the address hash (so a later
    import or form finds the contact unsubscribed and never mails them) and the consent records. A
    subscribed contact becomes `unsubscribed`; bounced or complained stays. Idempotent. Audit action
    `email_marketing.contact.erase` (the id only, never the address).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactErased | Error
    """

    return sync_detailed(
        contact_id=contact_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingContactErased | Error]:
    """Erase one person's data, keeping only what stops them being mailed again.

     Gated on `email_marketing.manage`. Blanks the email, phone, language, attributes and ZeroBounce
    verdict; deletes list memberships, tags and flow enrolments; blanks the address and number on every
    delivery (a queued one is skipped) and empties consent evidence. KEPT: the address hash (so a later
    import or form finds the contact unsubscribed and never mails them) and the consent records. A
    subscribed contact becomes `unsubscribed`; bounced or complained stays. Idempotent. Audit action
    `email_marketing.contact.erase` (the id only, never the address).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactErased | Error]
    """

    kwargs = _get_kwargs(
        contact_id=contact_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingContactErased | Error | None:
    """Erase one person's data, keeping only what stops them being mailed again.

     Gated on `email_marketing.manage`. Blanks the email, phone, language, attributes and ZeroBounce
    verdict; deletes list memberships, tags and flow enrolments; blanks the address and number on every
    delivery (a queued one is skipped) and empties consent evidence. KEPT: the address hash (so a later
    import or form finds the contact unsubscribed and never mails them) and the consent records. A
    subscribed contact becomes `unsubscribed`; bounced or complained stays. Idempotent. Audit action
    `email_marketing.contact.erase` (the id only, never the address).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactErased | Error
    """

    return (
        await asyncio_detailed(
            contact_id=contact_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
