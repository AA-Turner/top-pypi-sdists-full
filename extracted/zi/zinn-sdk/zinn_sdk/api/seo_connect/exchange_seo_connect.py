from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.exchange_seo_connect_body import ExchangeSeoConnectBody
from ...models.seo_connect_token import SeoConnectToken
from ...types import Response


def _get_kwargs(
    *,
    body: ExchangeSeoConnectBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connect/token",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoConnectToken | None:
    if response.status_code == 200:
        response_200 = SeoConnectToken.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoConnectToken]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ExchangeSeoConnectBody,
) -> Response[Error | SeoConnectToken]:
    """Exchange an approved device code for the site's connection token.

     The plugin polls this every `interval` seconds (RFC 8628 §3.4). Until the request is approved it
    answers `400` with `error.code` `authorization_pending`; polling faster is `slow_down`; a refused
    request is `access_denied`; an unknown, expired or already used code is `expired_token`. Once
    approved it answers `200` with the `zsc_` token — exactly once (`Cache-Control: no-store`); the
    engine stores only its SHA-256. A site that connects again to the same organization retires its
    previous token.

    Args:
        body (ExchangeSeoConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoConnectToken]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ExchangeSeoConnectBody,
) -> Error | SeoConnectToken | None:
    """Exchange an approved device code for the site's connection token.

     The plugin polls this every `interval` seconds (RFC 8628 §3.4). Until the request is approved it
    answers `400` with `error.code` `authorization_pending`; polling faster is `slow_down`; a refused
    request is `access_denied`; an unknown, expired or already used code is `expired_token`. Once
    approved it answers `200` with the `zsc_` token — exactly once (`Cache-Control: no-store`); the
    engine stores only its SHA-256. A site that connects again to the same organization retires its
    previous token.

    Args:
        body (ExchangeSeoConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoConnectToken
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ExchangeSeoConnectBody,
) -> Response[Error | SeoConnectToken]:
    """Exchange an approved device code for the site's connection token.

     The plugin polls this every `interval` seconds (RFC 8628 §3.4). Until the request is approved it
    answers `400` with `error.code` `authorization_pending`; polling faster is `slow_down`; a refused
    request is `access_denied`; an unknown, expired or already used code is `expired_token`. Once
    approved it answers `200` with the `zsc_` token — exactly once (`Cache-Control: no-store`); the
    engine stores only its SHA-256. A site that connects again to the same organization retires its
    previous token.

    Args:
        body (ExchangeSeoConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoConnectToken]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ExchangeSeoConnectBody,
) -> Error | SeoConnectToken | None:
    """Exchange an approved device code for the site's connection token.

     The plugin polls this every `interval` seconds (RFC 8628 §3.4). Until the request is approved it
    answers `400` with `error.code` `authorization_pending`; polling faster is `slow_down`; a refused
    request is `access_denied`; an unknown, expired or already used code is `expired_token`. Once
    approved it answers `200` with the `zsc_` token — exactly once (`Cache-Control: no-store`); the
    engine stores only its SHA-256. A site that connects again to the same organization retires its
    previous token.

    Args:
        body (ExchangeSeoConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoConnectToken
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
