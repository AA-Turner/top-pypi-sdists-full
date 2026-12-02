from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_warmup import EmailMarketingColdWarmup
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    mailbox_id: UUID,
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
        "url": "/v1/email-marketing/cold/mailboxes/{mailbox_id}/warmup".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdWarmup | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingColdWarmup.from_dict(response.json())

        return response_202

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
) -> Response[EmailMarketingColdWarmup | Error]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdWarmup | Error]:
    """Turn warm-up on for a mailbox.

     Gated on `email_marketing.manage`. The mailbox sends a few ordinary-looking emails a day to the
    organisation's other warming mailboxes and reads, un-spams and sometimes answers the ones it
    receives, through its own SMTP and IMAP login. A start after an auto-pause begins the ramp again at
    day 0. Refused with `409` (`CAMPAIGNS_COLD_UNVERIFIED`) until the mailbox has passed its check.
    Answers `202`: the durable loop runs in the background.

    Args:
        mailbox_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdWarmup | Error]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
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
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdWarmup | Error | None:
    """Turn warm-up on for a mailbox.

     Gated on `email_marketing.manage`. The mailbox sends a few ordinary-looking emails a day to the
    organisation's other warming mailboxes and reads, un-spams and sometimes answers the ones it
    receives, through its own SMTP and IMAP login. A start after an auto-pause begins the ramp again at
    day 0. Refused with `409` (`CAMPAIGNS_COLD_UNVERIFIED`) until the mailbox has passed its check.
    Answers `202`: the durable loop runs in the background.

    Args:
        mailbox_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdWarmup | Error
    """

    return sync_detailed(
        mailbox_id=mailbox_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdWarmup | Error]:
    """Turn warm-up on for a mailbox.

     Gated on `email_marketing.manage`. The mailbox sends a few ordinary-looking emails a day to the
    organisation's other warming mailboxes and reads, un-spams and sometimes answers the ones it
    receives, through its own SMTP and IMAP login. A start after an auto-pause begins the ramp again at
    day 0. Refused with `409` (`CAMPAIGNS_COLD_UNVERIFIED`) until the mailbox has passed its check.
    Answers `202`: the durable loop runs in the background.

    Args:
        mailbox_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdWarmup | Error]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdWarmup | Error | None:
    """Turn warm-up on for a mailbox.

     Gated on `email_marketing.manage`. The mailbox sends a few ordinary-looking emails a day to the
    organisation's other warming mailboxes and reads, un-spams and sometimes answers the ones it
    receives, through its own SMTP and IMAP login. A start after an auto-pause begins the ramp again at
    day 0. Refused with `409` (`CAMPAIGNS_COLD_UNVERIFIED`) until the mailbox has passed its check.
    Answers `202`: the durable loop runs in the background.

    Args:
        mailbox_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdWarmup | Error
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
