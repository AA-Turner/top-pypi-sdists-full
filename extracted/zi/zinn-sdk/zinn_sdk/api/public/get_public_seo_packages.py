from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_seo_packages import PublicSeoPackages
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/seo-packages",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicSeoPackages | None:
    if response.status_code == 200:
        response_200 = PublicSeoPackages.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PublicSeoPackages]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PublicSeoPackages]:
    """The managed SEO packages and their live prices, for the public sales page.

     **Anonymous.** The SEO services packages as the public sales page prints them: each package's
    monthly list price is its current catalogue row (USD), and the figures with the hosted discount and
    for paying months upfront are priced from that version's discount grants by the same code checkout
    uses. The line is sold in the app only, so `GET /v1/catalog/plans` omits it. While the SEO services
    sale is not open, `open` is `false` and `packages` is empty; a package without a live price row is
    omitted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicSeoPackages]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PublicSeoPackages | None:
    """The managed SEO packages and their live prices, for the public sales page.

     **Anonymous.** The SEO services packages as the public sales page prints them: each package's
    monthly list price is its current catalogue row (USD), and the figures with the hosted discount and
    for paying months upfront are priced from that version's discount grants by the same code checkout
    uses. The line is sold in the app only, so `GET /v1/catalog/plans` omits it. While the SEO services
    sale is not open, `open` is `false` and `packages` is empty; a package without a live price row is
    omitted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicSeoPackages
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PublicSeoPackages]:
    """The managed SEO packages and their live prices, for the public sales page.

     **Anonymous.** The SEO services packages as the public sales page prints them: each package's
    monthly list price is its current catalogue row (USD), and the figures with the hosted discount and
    for paying months upfront are priced from that version's discount grants by the same code checkout
    uses. The line is sold in the app only, so `GET /v1/catalog/plans` omits it. While the SEO services
    sale is not open, `open` is `false` and `packages` is empty; a package without a live price row is
    omitted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicSeoPackages]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PublicSeoPackages | None:
    """The managed SEO packages and their live prices, for the public sales page.

     **Anonymous.** The SEO services packages as the public sales page prints them: each package's
    monthly list price is its current catalogue row (USD), and the figures with the hosted discount and
    for paying months upfront are priced from that version's discount grants by the same code checkout
    uses. The line is sold in the app only, so `GET /v1/catalog/plans` omits it. While the SEO services
    sale is not open, `open` is `false` and `packages` is empty; a package without a live price row is
    omitted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicSeoPackages
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
