from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    sha256: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/branding/logo/{sha256}".format(
            sha256=quote(str(sha256), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sha256: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """One brand logo, as an image.

     The image bytes for a logo digest.

    ⛔ **Unauthenticated, deliberately.** Its readers are a browser painting a panel, a browser painting
    a reseller's *sign-in* page — which by definition has nobody signed in — and a client's own panel.
    Requiring a token would break the login page, which is the surface where a reseller's mark matters
    most.

    ⭐ What stands in for authentication is the digest: this is a content-addressed store, so asking for
    an object means already knowing the sha256 of its exact bytes. There is nothing to enumerate, and
    the image is one the brand publishes on its own public login page anyway.

    ⭐ Immutable: the bytes behind a digest can never change, so the response is cacheable for a year and
    a new logo is simply a new URL.

    Args:
        sha256 (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        sha256=sha256,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sha256: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """One brand logo, as an image.

     The image bytes for a logo digest.

    ⛔ **Unauthenticated, deliberately.** Its readers are a browser painting a panel, a browser painting
    a reseller's *sign-in* page — which by definition has nobody signed in — and a client's own panel.
    Requiring a token would break the login page, which is the surface where a reseller's mark matters
    most.

    ⭐ What stands in for authentication is the digest: this is a content-addressed store, so asking for
    an object means already knowing the sha256 of its exact bytes. There is nothing to enumerate, and
    the image is one the brand publishes on its own public login page anyway.

    ⭐ Immutable: the bytes behind a digest can never change, so the response is cacheable for a year and
    a new logo is simply a new URL.

    Args:
        sha256 (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        sha256=sha256,
        client=client,
    ).parsed


async def asyncio_detailed(
    sha256: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """One brand logo, as an image.

     The image bytes for a logo digest.

    ⛔ **Unauthenticated, deliberately.** Its readers are a browser painting a panel, a browser painting
    a reseller's *sign-in* page — which by definition has nobody signed in — and a client's own panel.
    Requiring a token would break the login page, which is the surface where a reseller's mark matters
    most.

    ⭐ What stands in for authentication is the digest: this is a content-addressed store, so asking for
    an object means already knowing the sha256 of its exact bytes. There is nothing to enumerate, and
    the image is one the brand publishes on its own public login page anyway.

    ⭐ Immutable: the bytes behind a digest can never change, so the response is cacheable for a year and
    a new logo is simply a new URL.

    Args:
        sha256 (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        sha256=sha256,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sha256: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """One brand logo, as an image.

     The image bytes for a logo digest.

    ⛔ **Unauthenticated, deliberately.** Its readers are a browser painting a panel, a browser painting
    a reseller's *sign-in* page — which by definition has nobody signed in — and a client's own panel.
    Requiring a token would break the login page, which is the surface where a reseller's mark matters
    most.

    ⭐ What stands in for authentication is the digest: this is a content-addressed store, so asking for
    an object means already knowing the sha256 of its exact bytes. There is nothing to enumerate, and
    the image is one the brand publishes on its own public login page anyway.

    ⭐ Immutable: the bytes behind a digest can never change, so the response is cacheable for a year and
    a new logo is simply a new URL.

    Args:
        sha256 (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            sha256=sha256,
            client=client,
        )
    ).parsed
