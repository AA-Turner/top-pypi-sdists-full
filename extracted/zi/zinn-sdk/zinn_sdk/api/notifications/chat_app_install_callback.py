from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_app_install_callback_provider import ChatAppInstallCallbackProvider
from ...types import UNSET, Response, Unset


def _get_kwargs(
    provider: ChatAppInstallCallbackProvider,
    *,
    code: str | Unset = UNSET,
    state: str,
    error: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["code"] = code

    params["state"] = state

    params["error"] = error

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/notification-connections/oauth/{provider}/callback".format(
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
    provider: ChatAppInstallCallbackProvider,
    *,
    client: AuthenticatedClient | Client,
    code: str | Unset = UNSET,
    state: str,
    error: str | Unset = UNSET,
) -> Response[Any]:
    """The vendor's browser redirect after "Add to Slack" / "Add to Discord".

     Unauthenticated: it trusts only the signed `state` and connects nothing by itself. It 302s to the
    dashboard's channels screen with `chat_app=finish` and a one-time ticket, or with
    `chat_app=cancelled|badState|providerRefused`. The member who started it completes it with
    `finishConnect`: that stores the channel's incoming webhook in Vault (never on the row), creates the
    organisation's connection or re-credentials the one already connected to that channel, and sends a
    test message.

    Args:
        provider (ChatAppInstallCallbackProvider):
        code (str | Unset):
        state (str):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        provider=provider,
        code=code,
        state=state,
        error=error,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    provider: ChatAppInstallCallbackProvider,
    *,
    client: AuthenticatedClient | Client,
    code: str | Unset = UNSET,
    state: str,
    error: str | Unset = UNSET,
) -> Response[Any]:
    """The vendor's browser redirect after "Add to Slack" / "Add to Discord".

     Unauthenticated: it trusts only the signed `state` and connects nothing by itself. It 302s to the
    dashboard's channels screen with `chat_app=finish` and a one-time ticket, or with
    `chat_app=cancelled|badState|providerRefused`. The member who started it completes it with
    `finishConnect`: that stores the channel's incoming webhook in Vault (never on the row), creates the
    organisation's connection or re-credentials the one already connected to that channel, and sends a
    test message.

    Args:
        provider (ChatAppInstallCallbackProvider):
        code (str | Unset):
        state (str):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        provider=provider,
        code=code,
        state=state,
        error=error,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
