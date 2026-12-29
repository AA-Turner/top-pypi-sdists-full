from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_mailbox import EmailMarketingColdMailbox
from ...models.email_marketing_cold_mailbox_update import EmailMarketingColdMailboxUpdate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    mailbox_id: UUID,
    *,
    body: EmailMarketingColdMailboxUpdate,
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
        "method": "patch",
        "url": "/v1/email-marketing/cold/mailboxes/{mailbox_id}".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdMailbox | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdMailbox.from_dict(response.json())

        return response_200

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
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailboxUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdMailbox | Error]:
    """Change a mailbox's name, daily cap, gap between sends or password, or pause it.

     Gated on `email_marketing.manage`. `daily_cap` is 1 to the cap ceiling; a cap above it is refused
    with `400`. A new `password` is stored and the mailbox is checked again at once; it is refused with
    `400` when the mailbox does not take one (`takes_password` is false).

    Args:
        mailbox_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailboxUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdMailbox | Error]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailboxUpdate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdMailbox | Error | None:
    """Change a mailbox's name, daily cap, gap between sends or password, or pause it.

     Gated on `email_marketing.manage`. `daily_cap` is 1 to the cap ceiling; a cap above it is refused
    with `400`. A new `password` is stored and the mailbox is checked again at once; it is refused with
    `400` when the mailbox does not take one (`takes_password` is false).

    Args:
        mailbox_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailboxUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdMailbox | Error
    """

    return sync_detailed(
        mailbox_id=mailbox_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailboxUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdMailbox | Error]:
    """Change a mailbox's name, daily cap, gap between sends or password, or pause it.

     Gated on `email_marketing.manage`. `daily_cap` is 1 to the cap ceiling; a cap above it is refused
    with `400`. A new `password` is stored and the mailbox is checked again at once; it is refused with
    `400` when the mailbox does not take one (`takes_password` is false).

    Args:
        mailbox_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailboxUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdMailbox | Error]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailboxUpdate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdMailbox | Error | None:
    """Change a mailbox's name, daily cap, gap between sends or password, or pause it.

     Gated on `email_marketing.manage`. `daily_cap` is 1 to the cap ceiling; a cap above it is refused
    with `400`. A new `password` is stored and the mailbox is checked again at once; it is refused with
    `400` when the mailbox does not take one (`takes_password` is false).

    Args:
        mailbox_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailboxUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdMailbox | Error
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
