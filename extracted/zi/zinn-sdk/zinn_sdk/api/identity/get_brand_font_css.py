from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    family: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/branding/font/{family}.css".format(
            family=quote(str(family), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    family: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | str]:
    """The `@font-face` rules for a self-hosted family.

     The stylesheet that installs a brand's chosen Google family — from **our** origin, not Google's.

    ⛔ **Unauthenticated, deliberately**, and for the same reason as the logo above: a stylesheet is
    fetched by a `<link>` in a page nobody has signed in to yet, and the branded sign-in screen is the
    first place it is needed. It discloses nothing — the bytes are a public, OFL-licensed font and the
    family name is on screen for any visitor.

    ⭐ Why we serve it at all rather than linking to `fonts.googleapis.com`: that link would send every
    one of a reseller's clients to a third party on every page load, with their IP address and a
    `Referer` naming the reseller's hostname, and would need a permanent CSP widening for every panel
    including those that picked a catalogue font. The family is fetched once, server-side, at install
    time.

    ⛔ A family that is not installed is a **404, never an empty 200**. An empty stylesheet renders in
    the fallback font with nothing red anywhere, and the reseller is told their typeface "did not work"
    with no way to find out why.

    Args:
        family (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        family=family,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    family: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | str | None:
    """The `@font-face` rules for a self-hosted family.

     The stylesheet that installs a brand's chosen Google family — from **our** origin, not Google's.

    ⛔ **Unauthenticated, deliberately**, and for the same reason as the logo above: a stylesheet is
    fetched by a `<link>` in a page nobody has signed in to yet, and the branded sign-in screen is the
    first place it is needed. It discloses nothing — the bytes are a public, OFL-licensed font and the
    family name is on screen for any visitor.

    ⭐ Why we serve it at all rather than linking to `fonts.googleapis.com`: that link would send every
    one of a reseller's clients to a third party on every page load, with their IP address and a
    `Referer` naming the reseller's hostname, and would need a permanent CSP widening for every panel
    including those that picked a catalogue font. The family is fetched once, server-side, at install
    time.

    ⛔ A family that is not installed is a **404, never an empty 200**. An empty stylesheet renders in
    the fallback font with nothing red anywhere, and the reseller is told their typeface "did not work"
    with no way to find out why.

    Args:
        family (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        family=family,
        client=client,
    ).parsed


async def asyncio_detailed(
    family: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | str]:
    """The `@font-face` rules for a self-hosted family.

     The stylesheet that installs a brand's chosen Google family — from **our** origin, not Google's.

    ⛔ **Unauthenticated, deliberately**, and for the same reason as the logo above: a stylesheet is
    fetched by a `<link>` in a page nobody has signed in to yet, and the branded sign-in screen is the
    first place it is needed. It discloses nothing — the bytes are a public, OFL-licensed font and the
    family name is on screen for any visitor.

    ⭐ Why we serve it at all rather than linking to `fonts.googleapis.com`: that link would send every
    one of a reseller's clients to a third party on every page load, with their IP address and a
    `Referer` naming the reseller's hostname, and would need a permanent CSP widening for every panel
    including those that picked a catalogue font. The family is fetched once, server-side, at install
    time.

    ⛔ A family that is not installed is a **404, never an empty 200**. An empty stylesheet renders in
    the fallback font with nothing red anywhere, and the reseller is told their typeface "did not work"
    with no way to find out why.

    Args:
        family (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        family=family,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    family: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | str | None:
    """The `@font-face` rules for a self-hosted family.

     The stylesheet that installs a brand's chosen Google family — from **our** origin, not Google's.

    ⛔ **Unauthenticated, deliberately**, and for the same reason as the logo above: a stylesheet is
    fetched by a `<link>` in a page nobody has signed in to yet, and the branded sign-in screen is the
    first place it is needed. It discloses nothing — the bytes are a public, OFL-licensed font and the
    family name is on screen for any visitor.

    ⭐ Why we serve it at all rather than linking to `fonts.googleapis.com`: that link would send every
    one of a reseller's clients to a third party on every page load, with their IP address and a
    `Referer` naming the reseller's hostname, and would need a permanent CSP widening for every panel
    including those that picked a catalogue font. The family is fetched once, server-side, at install
    time.

    ⛔ A family that is not installed is a **404, never an empty 200**. An empty stylesheet renders in
    the fallback font with nothing red anywhere, and the reseller is told their typeface "did not work"
    with no way to find out why.

    Args:
        family (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            family=family,
            client=client,
        )
    ).parsed
