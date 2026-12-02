from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press import SiteWordPress
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/update".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteWordPress | None:
    if response.status_code == 202:
        response_202 = SiteWordPress.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
) -> Response[Error | SiteWordPress]:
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
) -> Response[Error | SiteWordPress]:
    """Update WordPress core on a site.

     Asks the vendor to update WordPress itself. `202` and not `200`: the platform acknowledges and
    updates afterwards, so the state in the body is the install as it reads **now** and usually still
    shows the old version. Returning `200` with a version the site is not running is exactly the lie
    this status exists to avoid — the client re-reads `getSiteWordPress` rather than trusting the body
    as final.

    Refused `422` before the vendor is called when the package type does not carry `wp_updates`, or when
    WordPress is not installed. `404` for a site with no vendor hosting package. Requires `sites.view`
    and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPress]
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
) -> Error | SiteWordPress | None:
    """Update WordPress core on a site.

     Asks the vendor to update WordPress itself. `202` and not `200`: the platform acknowledges and
    updates afterwards, so the state in the body is the install as it reads **now** and usually still
    shows the old version. Returning `200` with a version the site is not running is exactly the lie
    this status exists to avoid — the client re-reads `getSiteWordPress` rather than trusting the body
    as final.

    Refused `422` before the vendor is called when the package type does not carry `wp_updates`, or when
    WordPress is not installed. `404` for a site with no vendor hosting package. Requires `sites.view`
    and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPress
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPress]:
    """Update WordPress core on a site.

     Asks the vendor to update WordPress itself. `202` and not `200`: the platform acknowledges and
    updates afterwards, so the state in the body is the install as it reads **now** and usually still
    shows the old version. Returning `200` with a version the site is not running is exactly the lie
    this status exists to avoid — the client re-reads `getSiteWordPress` rather than trusting the body
    as final.

    Refused `422` before the vendor is called when the package type does not carry `wp_updates`, or when
    WordPress is not installed. `404` for a site with no vendor hosting package. Requires `sites.view`
    and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPress]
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
) -> Error | SiteWordPress | None:
    """Update WordPress core on a site.

     Asks the vendor to update WordPress itself. `202` and not `200`: the platform acknowledges and
    updates afterwards, so the state in the body is the install as it reads **now** and usually still
    shows the old version. Returning `200` with a version the site is not running is exactly the lie
    this status exists to avoid — the client re-reads `getSiteWordPress` rather than trusting the body
    as final.

    Refused `422` before the vendor is called when the package type does not carry `wp_updates`, or when
    WordPress is not installed. `404` for a site with no vendor hosting package. Requires `sites.view`
    and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPress
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
