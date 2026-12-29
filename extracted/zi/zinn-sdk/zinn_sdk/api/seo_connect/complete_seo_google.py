from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "url": "/v1/seo-connection/google/callback",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 302:
        response_302 = cast(Any, None)
        return response_302

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> Response[Any | str]:
    """Google's return after consent (a browser redirect).

     Anonymous: Google redirects the person's browser here. Authorised by the signed `state` alone (15
    minutes). Stores nothing: it shows a page that names the WordPress site and what it asks for, and
    `confirmSeoGoogle` takes the answer. A refusal at Google redirects to that site with
    `zseo_google=cancelled`. An unreadable state goes to the help page, never to an address taken from
    the request.

    Args:
        state (str):
        code (str | Unset):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | str]
    """

    kwargs = _get_kwargs(
        state=state,
        code=code,
        error=error,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: str,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> Any | str | None:
    """Google's return after consent (a browser redirect).

     Anonymous: Google redirects the person's browser here. Authorised by the signed `state` alone (15
    minutes). Stores nothing: it shows a page that names the WordPress site and what it asks for, and
    `confirmSeoGoogle` takes the answer. A refusal at Google redirects to that site with
    `zseo_google=cancelled`. An unreadable state goes to the help page, never to an address taken from
    the request.

    Args:
        state (str):
        code (str | Unset):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | str
    """

    return sync_detailed(
        client=client,
        state=state,
        code=code,
        error=error,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> Response[Any | str]:
    """Google's return after consent (a browser redirect).

     Anonymous: Google redirects the person's browser here. Authorised by the signed `state` alone (15
    minutes). Stores nothing: it shows a page that names the WordPress site and what it asks for, and
    `confirmSeoGoogle` takes the answer. A refusal at Google redirects to that site with
    `zseo_google=cancelled`. An unreadable state goes to the help page, never to an address taken from
    the request.

    Args:
        state (str):
        code (str | Unset):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | str]
    """

    kwargs = _get_kwargs(
        state=state,
        code=code,
        error=error,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: str,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> Any | str | None:
    """Google's return after consent (a browser redirect).

     Anonymous: Google redirects the person's browser here. Authorised by the signed `state` alone (15
    minutes). Stores nothing: it shows a page that names the WordPress site and what it asks for, and
    `confirmSeoGoogle` takes the answer. A refusal at Google redirects to that site with
    `zseo_google=cancelled`. An unreadable state goes to the help page, never to an address taken from
    the request.

    Args:
        state (str):
        code (str | Unset):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | str
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            code=code,
            error=error,
        )
    ).parsed
