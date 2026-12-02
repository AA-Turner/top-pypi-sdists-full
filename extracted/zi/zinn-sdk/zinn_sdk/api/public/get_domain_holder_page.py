from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    accept_language: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_language, Unset):
        headers["Accept-Language"] = str(accept_language)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/domain-holder/page",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    accept_language: str | Unset = UNSET,
) -> Response[str]:
    """The page a parked domain shows, in the visitor's language.

     Served by the holder-page edge for every hostname it admits (docs/845): a tiny, self-contained HTML
    page saying the domain is registered with Zinn Digital®, with a link to zinndigital.com. Identical
    for every parked domain — it carries no customer data and echoes nothing the visitor sends. The
    language is negotiated from `Accept-Language` across every enabled locale (right-to-left languages
    get `dir="rtl"`); each string falls back to English until its translation is up to date. `noindex`,
    cached per language.

    Args:
        accept_language (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        accept_language=accept_language,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    accept_language: str | Unset = UNSET,
) -> str | None:
    """The page a parked domain shows, in the visitor's language.

     Served by the holder-page edge for every hostname it admits (docs/845): a tiny, self-contained HTML
    page saying the domain is registered with Zinn Digital®, with a link to zinndigital.com. Identical
    for every parked domain — it carries no customer data and echoes nothing the visitor sends. The
    language is negotiated from `Accept-Language` across every enabled locale (right-to-left languages
    get `dir="rtl"`); each string falls back to English until its translation is up to date. `noindex`,
    cached per language.

    Args:
        accept_language (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return sync_detailed(
        client=client,
        accept_language=accept_language,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    accept_language: str | Unset = UNSET,
) -> Response[str]:
    """The page a parked domain shows, in the visitor's language.

     Served by the holder-page edge for every hostname it admits (docs/845): a tiny, self-contained HTML
    page saying the domain is registered with Zinn Digital®, with a link to zinndigital.com. Identical
    for every parked domain — it carries no customer data and echoes nothing the visitor sends. The
    language is negotiated from `Accept-Language` across every enabled locale (right-to-left languages
    get `dir="rtl"`); each string falls back to English until its translation is up to date. `noindex`,
    cached per language.

    Args:
        accept_language (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        accept_language=accept_language,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    accept_language: str | Unset = UNSET,
) -> str | None:
    """The page a parked domain shows, in the visitor's language.

     Served by the holder-page edge for every hostname it admits (docs/845): a tiny, self-contained HTML
    page saying the domain is registered with Zinn Digital®, with a link to zinndigital.com. Identical
    for every parked domain — it carries no customer data and echoes nothing the visitor sends. The
    language is negotiated from `Accept-Language` across every enabled locale (right-to-left languages
    get `dir="rtl"`); each string falls back to English until its translation is up to date. `noindex`,
    cached per language.

    Args:
        accept_language (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return (
        await asyncio_detailed(
            client=client,
            accept_language=accept_language,
        )
    ).parsed
