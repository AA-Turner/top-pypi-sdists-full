from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: str | Unset = UNSET,
    oauth_token: str | Unset = UNSET,
    oauth_verifier: str | Unset = UNSET,
    denied: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["state"] = state

    params["oauth_token"] = oauth_token

    params["oauth_verifier"] = oauth_verifier

    params["denied"] = denied

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connect/x/callback",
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
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = UNSET,
    oauth_token: str | Unset = UNSET,
    oauth_verifier: str | Unset = UNSET,
    denied: str | Unset = UNSET,
) -> Response[Any]:
    """X returns the browser here after the person authorises Zinn® Ads.

     Unauthenticated by design: its authority is the signed `state` (carried on the return address the
    engine gave X, and signed for X — a Google or Microsoft state is refused) plus the request token's
    secret kept in Vault, used once. `denied` (the person said no) is `connect=cancelled`; a missing
    token or verifier, or an expired sign-in, is `connect=failed`. Always answers with a redirect to the
    dashboard.

    Args:
        state (str | Unset):
        oauth_token (str | Unset):
        oauth_verifier (str | Unset):
        denied (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        state=state,
        oauth_token=oauth_token,
        oauth_verifier=oauth_verifier,
        denied=denied,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = UNSET,
    oauth_token: str | Unset = UNSET,
    oauth_verifier: str | Unset = UNSET,
    denied: str | Unset = UNSET,
) -> Response[Any]:
    """X returns the browser here after the person authorises Zinn® Ads.

     Unauthenticated by design: its authority is the signed `state` (carried on the return address the
    engine gave X, and signed for X — a Google or Microsoft state is refused) plus the request token's
    secret kept in Vault, used once. `denied` (the person said no) is `connect=cancelled`; a missing
    token or verifier, or an expired sign-in, is `connect=failed`. Always answers with a redirect to the
    dashboard.

    Args:
        state (str | Unset):
        oauth_token (str | Unset):
        oauth_verifier (str | Unset):
        denied (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        state=state,
        oauth_token=oauth_token,
        oauth_verifier=oauth_verifier,
        denied=denied,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
