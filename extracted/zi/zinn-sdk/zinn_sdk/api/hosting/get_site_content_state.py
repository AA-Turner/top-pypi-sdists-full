from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_content_state import SiteContentState
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/content".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteContentState | None:
    if response.status_code == 200:
        response_200 = SiteContentState.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteContentState]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteContentState]:
    """Whether anything has been published to a site yet.

     `empty` when the site has nothing to serve — on our own servers, no `index.php`, `index.html` or
    `index.htm` in its document root; on an edge host, no deployment that went live. `present` when it
    has content, and `unknown` when the server could not be asked, which a client must never render as
    empty. Content uploaded by FTP, SSH or an import counts, because the server is asked rather than the
    deploy history. An empty site's own domain serves a holding page to visitors until something is
    published. Not polled: the answer is reused for two minutes. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteContentState]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteContentState | None:
    """Whether anything has been published to a site yet.

     `empty` when the site has nothing to serve — on our own servers, no `index.php`, `index.html` or
    `index.htm` in its document root; on an edge host, no deployment that went live. `present` when it
    has content, and `unknown` when the server could not be asked, which a client must never render as
    empty. Content uploaded by FTP, SSH or an import counts, because the server is asked rather than the
    deploy history. An empty site's own domain serves a holding page to visitors until something is
    published. Not polled: the answer is reused for two minutes. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteContentState
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteContentState]:
    """Whether anything has been published to a site yet.

     `empty` when the site has nothing to serve — on our own servers, no `index.php`, `index.html` or
    `index.htm` in its document root; on an edge host, no deployment that went live. `present` when it
    has content, and `unknown` when the server could not be asked, which a client must never render as
    empty. Content uploaded by FTP, SSH or an import counts, because the server is asked rather than the
    deploy history. An empty site's own domain serves a holding page to visitors until something is
    published. Not polled: the answer is reused for two minutes. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteContentState]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteContentState | None:
    """Whether anything has been published to a site yet.

     `empty` when the site has nothing to serve — on our own servers, no `index.php`, `index.html` or
    `index.htm` in its document root; on an edge host, no deployment that went live. `present` when it
    has content, and `unknown` when the server could not be asked, which a client must never render as
    empty. Content uploaded by FTP, SSH or an import counts, because the server is asked rather than the
    deploy history. An empty site's own domain serves a holding page to visitors until something is
    published. Not polled: the answer is reused for two minutes. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteContentState
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
