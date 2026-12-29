from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_mailbox_o_auth_callback_provider import (
    EmailMarketingColdMailboxOAuthCallbackProvider,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    provider: EmailMarketingColdMailboxOAuthCallbackProvider,
    *,
    state: str,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["state"] = state

    params["code"] = code

    params["error"] = error

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/cold/oauth/{provider}/callback".format(
            provider=quote(str(provider), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | None:
    if response.status_code == 302:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    provider: EmailMarketingColdMailboxOAuthCallbackProvider,
    *,
    client: AuthenticatedClient | Client,
    state: str,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> Response[Any]:
    """Where Google or Microsoft returns the browser after the sign-in.

     Anonymous (the provider redirects a browser with no token); authorised by the signed `state` alone,
    valid ten minutes, and only on the callback of the provider the state was minted for. Always answers
    `302` to the Cold Outreach page with `mailboxOAuth=finish|cancelled|failed`. It connects nothing by
    itself: with `finish` comes a one-time ticket, which the member who started it completes with
    `finishConnect`.

    Args:
        provider (EmailMarketingColdMailboxOAuthCallbackProvider):
        state (str):
        code (str | Unset):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        provider=provider,
        state=state,
        code=code,
        error=error,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    provider: EmailMarketingColdMailboxOAuthCallbackProvider,
    *,
    client: AuthenticatedClient | Client,
    state: str,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> Response[Any]:
    """Where Google or Microsoft returns the browser after the sign-in.

     Anonymous (the provider redirects a browser with no token); authorised by the signed `state` alone,
    valid ten minutes, and only on the callback of the provider the state was minted for. Always answers
    `302` to the Cold Outreach page with `mailboxOAuth=finish|cancelled|failed`. It connects nothing by
    itself: with `finish` comes a one-time ticket, which the member who started it completes with
    `finishConnect`.

    Args:
        provider (EmailMarketingColdMailboxOAuthCallbackProvider):
        state (str):
        code (str | Unset):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        provider=provider,
        state=state,
        code=code,
        error=error,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
