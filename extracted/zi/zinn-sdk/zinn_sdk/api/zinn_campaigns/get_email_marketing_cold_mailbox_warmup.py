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
        "method": "get",
        "url": "/v1/email-marketing/cold/mailboxes/{mailbox_id}/warmup".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdWarmup | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdWarmup.from_dict(response.json())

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
    """A mailbox's warm-up panel.

     Gated on `email_marketing.view`. The mailbox's warm-up state (`off`, `running`, or `paused` after an
    auto-pause, `paused_code` says why), the ramp day and today's target (2 a day on the first day, 2
    more each day, up to `ceiling`), how many of the org's other warming mailboxes it mails (`partners`,
    the pool never crosses organisations), the last 7 days' counts and a 14-day chart (`docs/1052`
    §11.8).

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
    """A mailbox's warm-up panel.

     Gated on `email_marketing.view`. The mailbox's warm-up state (`off`, `running`, or `paused` after an
    auto-pause, `paused_code` says why), the ramp day and today's target (2 a day on the first day, 2
    more each day, up to `ceiling`), how many of the org's other warming mailboxes it mails (`partners`,
    the pool never crosses organisations), the last 7 days' counts and a 14-day chart (`docs/1052`
    §11.8).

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
    """A mailbox's warm-up panel.

     Gated on `email_marketing.view`. The mailbox's warm-up state (`off`, `running`, or `paused` after an
    auto-pause, `paused_code` says why), the ramp day and today's target (2 a day on the first day, 2
    more each day, up to `ceiling`), how many of the org's other warming mailboxes it mails (`partners`,
    the pool never crosses organisations), the last 7 days' counts and a 14-day chart (`docs/1052`
    §11.8).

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
    """A mailbox's warm-up panel.

     Gated on `email_marketing.view`. The mailbox's warm-up state (`off`, `running`, or `paused` after an
    auto-pause, `paused_code` says why), the ramp day and today's target (2 a day on the first day, 2
    more each day, up to `ceiling`), how many of the org's other warming mailboxes it mails (`partners`,
    the pool never crosses organisations), the last 7 days' counts and a 14-day chart (`docs/1052`
    §11.8).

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
