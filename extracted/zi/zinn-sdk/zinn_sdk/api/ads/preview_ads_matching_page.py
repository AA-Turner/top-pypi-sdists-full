from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.preview_ads_matching_page_response_200 import PreviewAdsMatchingPageResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    page_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/matching-pages/{page_id}/preview".format(
            connection_id=quote(str(connection_id), safe=""),
            page_id=quote(str(page_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PreviewAdsMatchingPageResponse200 | None:
    if response.status_code == 200:
        response_200 = PreviewAdsMatchingPageResponse200.from_dict(response.json())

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
) -> Response[Error | PreviewAdsMatchingPageResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | PreviewAdsMatchingPageResponse200]:
    """The server-rendered page, exactly as it will be published (za-N6).

     Gated on `ads.view`. The full HTML document (title, description, canonical, hreflang alternates,
    JSON-LD, the language's own direction) in the site's own language or, with `locale`, one of its
    translations. `422 landingPageState` before the page is written.

    Args:
        connection_id (UUID):
        page_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewAdsMatchingPageResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        page_id=page_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | PreviewAdsMatchingPageResponse200 | None:
    """The server-rendered page, exactly as it will be published (za-N6).

     Gated on `ads.view`. The full HTML document (title, description, canonical, hreflang alternates,
    JSON-LD, the language's own direction) in the site's own language or, with `locale`, one of its
    translations. `422 landingPageState` before the page is written.

    Args:
        connection_id (UUID):
        page_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewAdsMatchingPageResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        page_id=page_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | PreviewAdsMatchingPageResponse200]:
    """The server-rendered page, exactly as it will be published (za-N6).

     Gated on `ads.view`. The full HTML document (title, description, canonical, hreflang alternates,
    JSON-LD, the language's own direction) in the site's own language or, with `locale`, one of its
    translations. `422 landingPageState` before the page is written.

    Args:
        connection_id (UUID):
        page_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewAdsMatchingPageResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        page_id=page_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | PreviewAdsMatchingPageResponse200 | None:
    """The server-rendered page, exactly as it will be published (za-N6).

     Gated on `ads.view`. The full HTML document (title, description, canonical, hreflang alternates,
    JSON-LD, the language's own direction) in the site's own language or, with `locale`, one of its
    translations. `422 landingPageState` before the page is written.

    Args:
        connection_id (UUID):
        page_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewAdsMatchingPageResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            page_id=page_id,
            client=client,
            locale=locale,
        )
    ).parsed
