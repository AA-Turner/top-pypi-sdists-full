from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_mailbox import EmailMarketingColdMailbox
from ...models.email_marketing_cold_mailbox_create import EmailMarketingColdMailboxCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingColdMailboxCreate,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/email-marketing/cold/mailboxes",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdMailbox | Error | None:
    if response.status_code == 201:
        response_201 = EmailMarketingColdMailbox.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdMailbox | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailboxCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdMailbox | Error]:
    """Connect a mailbox (SMTP to send, IMAP to read replies) for Cold Outreach.

     Gated on `email_marketing.manage`. The mailbox must be the customer's own: a domain we host, a
    domain whose mail we receive, one of our own domains, or a domain the organisation already sends
    opted-in campaigns from is refused (`refusal.campaigns.cold*`), so cold mail never shares reputation
    with marketing or hosted mail. The password goes to the secret store and is never returned. The
    mailbox is checked in the background at once (`verifying`). `403` while the mode is not open to the
    organisation; `409` when the address is already connected. `404` (`refusal.campaigns.gone`) when the
    caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailboxCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdMailbox | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailboxCreate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdMailbox | Error | None:
    """Connect a mailbox (SMTP to send, IMAP to read replies) for Cold Outreach.

     Gated on `email_marketing.manage`. The mailbox must be the customer's own: a domain we host, a
    domain whose mail we receive, one of our own domains, or a domain the organisation already sends
    opted-in campaigns from is refused (`refusal.campaigns.cold*`), so cold mail never shares reputation
    with marketing or hosted mail. The password goes to the secret store and is never returned. The
    mailbox is checked in the background at once (`verifying`). `403` while the mode is not open to the
    organisation; `409` when the address is already connected. `404` (`refusal.campaigns.gone`) when the
    caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailboxCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdMailbox | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailboxCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdMailbox | Error]:
    """Connect a mailbox (SMTP to send, IMAP to read replies) for Cold Outreach.

     Gated on `email_marketing.manage`. The mailbox must be the customer's own: a domain we host, a
    domain whose mail we receive, one of our own domains, or a domain the organisation already sends
    opted-in campaigns from is refused (`refusal.campaigns.cold*`), so cold mail never shares reputation
    with marketing or hosted mail. The password goes to the secret store and is never returned. The
    mailbox is checked in the background at once (`verifying`). `403` while the mode is not open to the
    organisation; `409` when the address is already connected. `404` (`refusal.campaigns.gone`) when the
    caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailboxCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdMailbox | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailboxCreate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdMailbox | Error | None:
    """Connect a mailbox (SMTP to send, IMAP to read replies) for Cold Outreach.

     Gated on `email_marketing.manage`. The mailbox must be the customer's own: a domain we host, a
    domain whose mail we receive, one of our own domains, or a domain the organisation already sends
    opted-in campaigns from is refused (`refusal.campaigns.cold*`), so cold mail never shares reputation
    with marketing or hosted mail. The password goes to the secret store and is never returned. The
    mailbox is checked in the background at once (`verifying`). `403` while the mode is not open to the
    organisation; `409` when the address is already connected. `404` (`refusal.campaigns.gone`) when the
    caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailboxCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdMailbox | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
