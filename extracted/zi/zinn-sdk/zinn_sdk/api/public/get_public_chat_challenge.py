from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    public_key: str,
    *,
    origin: str,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["origin"] = origin

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/chat/{public_key}/challenge".format(
            public_key=quote(str(public_key), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    origin: str,
    locale: str | Unset = UNSET,
) -> Response[Error | str]:
    """The ticket form's Turnstile challenge, as a page to frame (our own chat only).

     **Anonymous.** An HTML page holding one Cloudflare Turnstile challenge. The chat's ticket form
    frames it and receives the token by `postMessage`, so one Turnstile widget (listing our own API
    hostname) serves every site the chat runs on — a widget lists at most 10 hostnames and an account
    holds at most 20 widgets (Q272).

    An iframe navigation sends no `Origin`, so the parent page is named in `origin` and must be one the
    widget lists; the response's `frame-ancestors` is exactly that origin and the token is posted to it
    alone. `404` for every customer's widget, for an origin the widget does not list, and when no
    Turnstile site key is configured.

    Args:
        public_key (str):
        origin (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        origin=origin,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    origin: str,
    locale: str | Unset = UNSET,
) -> Error | str | None:
    """The ticket form's Turnstile challenge, as a page to frame (our own chat only).

     **Anonymous.** An HTML page holding one Cloudflare Turnstile challenge. The chat's ticket form
    frames it and receives the token by `postMessage`, so one Turnstile widget (listing our own API
    hostname) serves every site the chat runs on — a widget lists at most 10 hostnames and an account
    holds at most 20 widgets (Q272).

    An iframe navigation sends no `Origin`, so the parent page is named in `origin` and must be one the
    widget lists; the response's `frame-ancestors` is exactly that origin and the token is posted to it
    alone. `404` for every customer's widget, for an origin the widget does not list, and when no
    Turnstile site key is configured.

    Args:
        public_key (str):
        origin (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        public_key=public_key,
        client=client,
        origin=origin,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    origin: str,
    locale: str | Unset = UNSET,
) -> Response[Error | str]:
    """The ticket form's Turnstile challenge, as a page to frame (our own chat only).

     **Anonymous.** An HTML page holding one Cloudflare Turnstile challenge. The chat's ticket form
    frames it and receives the token by `postMessage`, so one Turnstile widget (listing our own API
    hostname) serves every site the chat runs on — a widget lists at most 10 hostnames and an account
    holds at most 20 widgets (Q272).

    An iframe navigation sends no `Origin`, so the parent page is named in `origin` and must be one the
    widget lists; the response's `frame-ancestors` is exactly that origin and the token is posted to it
    alone. `404` for every customer's widget, for an origin the widget does not list, and when no
    Turnstile site key is configured.

    Args:
        public_key (str):
        origin (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        origin=origin,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    origin: str,
    locale: str | Unset = UNSET,
) -> Error | str | None:
    """The ticket form's Turnstile challenge, as a page to frame (our own chat only).

     **Anonymous.** An HTML page holding one Cloudflare Turnstile challenge. The chat's ticket form
    frames it and receives the token by `postMessage`, so one Turnstile widget (listing our own API
    hostname) serves every site the chat runs on — a widget lists at most 10 hostnames and an account
    holds at most 20 widgets (Q272).

    An iframe navigation sends no `Origin`, so the parent page is named in `origin` and must be one the
    widget lists; the response's `frame-ancestors` is exactly that origin and the token is posted to it
    alone. `404` for every customer's widget, for an origin the widget does not list, and when no
    Turnstile site key is configured.

    Args:
        public_key (str):
        origin (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            client=client,
            origin=origin,
            locale=locale,
        )
    ).parsed
