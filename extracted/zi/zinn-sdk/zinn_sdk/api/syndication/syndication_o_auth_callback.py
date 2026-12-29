from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.syndication_o_auth_callback_provider import SyndicationOAuthCallbackProvider
from ...types import UNSET, Response, Unset


def _get_kwargs(
    provider: SyndicationOAuthCallbackProvider,
    *,
    code: str | Unset = UNSET,
    state: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["code"] = code

    params["state"] = state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/syndication/oauth/{provider}/callback".format(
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
    provider: SyndicationOAuthCallbackProvider,
    *,
    client: AuthenticatedClient | Client,
    code: str | Unset = UNSET,
    state: str,
) -> Response[Any]:
    """The provider's browser redirect after consent.

     Unauthenticated: it trusts only the signed `state` and connects nothing by itself. It 302s to the
    screen that started it with `social=finish` and a one-time ticket, which the member who started it
    completes with `finishConnect`, or with `social=cancelled|badState|providerRefused`. (A connect our
    own staff start for our platform organisation is completed here.)

    Args:
        provider (SyndicationOAuthCallbackProvider):
        code (str | Unset):
        state (str):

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
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    provider: SyndicationOAuthCallbackProvider,
    *,
    client: AuthenticatedClient | Client,
    code: str | Unset = UNSET,
    state: str,
) -> Response[Any]:
    """The provider's browser redirect after consent.

     Unauthenticated: it trusts only the signed `state` and connects nothing by itself. It 302s to the
    screen that started it with `social=finish` and a one-time ticket, which the member who started it
    completes with `finishConnect`, or with `social=cancelled|badState|providerRefused`. (A connect our
    own staff start for our platform organisation is completed here.)

    Args:
        provider (SyndicationOAuthCallbackProvider):
        code (str | Unset):
        state (str):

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
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
