from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.purge_seo_cdn_response_200 import PurgeSeoCdnResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/cdn/purge",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PurgeSeoCdnResponse200 | None:
    if response.status_code == 200:
        response_200 = PurgeSeoCdnResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PurgeSeoCdnResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | PurgeSeoCdnResponse200]:
    """Drop everything the site's Zinn® CDN has cached. Free.

     The next request for each file is read from the site again. Called by the plugin's purge button and
    when the site's media, theme or plugins change. `404` when the CDN is not on. Audited. Needs
    `seo.run`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PurgeSeoCdnResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | PurgeSeoCdnResponse200 | None:
    """Drop everything the site's Zinn® CDN has cached. Free.

     The next request for each file is read from the site again. Called by the plugin's purge button and
    when the site's media, theme or plugins change. `404` when the CDN is not on. Audited. Needs
    `seo.run`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PurgeSeoCdnResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | PurgeSeoCdnResponse200]:
    """Drop everything the site's Zinn® CDN has cached. Free.

     The next request for each file is read from the site again. Called by the plugin's purge button and
    when the site's media, theme or plugins change. `404` when the CDN is not on. Audited. Needs
    `seo.run`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PurgeSeoCdnResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | PurgeSeoCdnResponse200 | None:
    """Drop everything the site's Zinn® CDN has cached. Free.

     The next request for each file is read from the site again. Called by the plugin's purge button and
    when the site's media, theme or plugins change. `404` when the CDN is not on. Audited. Needs
    `seo.run`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PurgeSeoCdnResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
