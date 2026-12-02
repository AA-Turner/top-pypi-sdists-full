from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.begin_email_marketing_cold_mailbox_o_auth_mode import BeginEmailMarketingColdMailboxOAuthMode
from ...models.begin_email_marketing_cold_mailbox_o_auth_response_200 import (
    BeginEmailMarketingColdMailboxOAuthResponse200,
)
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    mode: BeginEmailMarketingColdMailboxOAuthMode,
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
        "url": "/v1/email-marketing/cold/mailboxes/oauth/{mode}/begin".format(
            mode=quote(str(mode), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = BeginEmailMarketingColdMailboxOAuthResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mode: BeginEmailMarketingColdMailboxOAuthMode,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error]:
    """Start connecting a mailbox by signing in with Google or Microsoft.

     Gated on `email_marketing.manage` and an open Cold Outreach. Answers the provider's consent URL;
    send the browser there. The provider returns it to `GET /v1/email-
    marketing/cold/oauth/{provider}/callback` (`google` or `microsoft`), which connects the signed-in
    address (or reconnects it) and starts its check. Nothing is stored before that. A Google sign-in
    asks for `gmail.send` only: the mailbox sends through the Gmail API and is never read (no IMAP); a
    Microsoft sign-in sends and reads with XOAUTH2.

    Args:
        mode (BeginEmailMarketingColdMailboxOAuthMode):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error]
    """

    kwargs = _get_kwargs(
        mode=mode,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mode: BeginEmailMarketingColdMailboxOAuthMode,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error | None:
    """Start connecting a mailbox by signing in with Google or Microsoft.

     Gated on `email_marketing.manage` and an open Cold Outreach. Answers the provider's consent URL;
    send the browser there. The provider returns it to `GET /v1/email-
    marketing/cold/oauth/{provider}/callback` (`google` or `microsoft`), which connects the signed-in
    address (or reconnects it) and starts its check. Nothing is stored before that. A Google sign-in
    asks for `gmail.send` only: the mailbox sends through the Gmail API and is never read (no IMAP); a
    Microsoft sign-in sends and reads with XOAUTH2.

    Args:
        mode (BeginEmailMarketingColdMailboxOAuthMode):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error
    """

    return sync_detailed(
        mode=mode,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    mode: BeginEmailMarketingColdMailboxOAuthMode,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error]:
    """Start connecting a mailbox by signing in with Google or Microsoft.

     Gated on `email_marketing.manage` and an open Cold Outreach. Answers the provider's consent URL;
    send the browser there. The provider returns it to `GET /v1/email-
    marketing/cold/oauth/{provider}/callback` (`google` or `microsoft`), which connects the signed-in
    address (or reconnects it) and starts its check. Nothing is stored before that. A Google sign-in
    asks for `gmail.send` only: the mailbox sends through the Gmail API and is never read (no IMAP); a
    Microsoft sign-in sends and reads with XOAUTH2.

    Args:
        mode (BeginEmailMarketingColdMailboxOAuthMode):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error]
    """

    kwargs = _get_kwargs(
        mode=mode,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mode: BeginEmailMarketingColdMailboxOAuthMode,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error | None:
    """Start connecting a mailbox by signing in with Google or Microsoft.

     Gated on `email_marketing.manage` and an open Cold Outreach. Answers the provider's consent URL;
    send the browser there. The provider returns it to `GET /v1/email-
    marketing/cold/oauth/{provider}/callback` (`google` or `microsoft`), which connects the signed-in
    address (or reconnects it) and starts its check. Nothing is stored before that. A Google sign-in
    asks for `gmail.send` only: the mailbox sends through the Gmail API and is never read (no IMAP); a
    Microsoft sign-in sends and reads with XOAUTH2.

    Args:
        mode (BeginEmailMarketingColdMailboxOAuthMode):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | BeginEmailMarketingColdMailboxOAuthResponse200 | Error
    """

    return (
        await asyncio_detailed(
            mode=mode,
            client=client,
            org_id=org_id,
        )
    ).parsed
