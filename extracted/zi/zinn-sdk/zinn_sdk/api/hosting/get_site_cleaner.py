from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cleaner import SiteCleaner
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cleaner".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCleaner | None:
    if response.status_code == 200:
        response_200 = SiteCleaner.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteCleaner]:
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
) -> Response[Error | SiteCleaner]:
    """Read a site's Site Cleaner state.

     The Site Cleaner (`site_cleaner`, s1014 B01, docs/1081 §7) for this site: whether the add-on is on
    sale to the organisation and active on the account (one subscription cleans every website), its
    prices in the caller's currency (`site_cleaner` monthly, `site_cleaner_yearly` yearly), the
    scheduled clean, the latest scan (the free preview, with every item that could go), the job in
    flight and the recent jobs. `supported` is false for a site not hosted on our own servers or not
    online. Buy it through `purchaseExtra`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCleaner]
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
) -> Error | SiteCleaner | None:
    """Read a site's Site Cleaner state.

     The Site Cleaner (`site_cleaner`, s1014 B01, docs/1081 §7) for this site: whether the add-on is on
    sale to the organisation and active on the account (one subscription cleans every website), its
    prices in the caller's currency (`site_cleaner` monthly, `site_cleaner_yearly` yearly), the
    scheduled clean, the latest scan (the free preview, with every item that could go), the job in
    flight and the recent jobs. `supported` is false for a site not hosted on our own servers or not
    online. Buy it through `purchaseExtra`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCleaner
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCleaner]:
    """Read a site's Site Cleaner state.

     The Site Cleaner (`site_cleaner`, s1014 B01, docs/1081 §7) for this site: whether the add-on is on
    sale to the organisation and active on the account (one subscription cleans every website), its
    prices in the caller's currency (`site_cleaner` monthly, `site_cleaner_yearly` yearly), the
    scheduled clean, the latest scan (the free preview, with every item that could go), the job in
    flight and the recent jobs. `supported` is false for a site not hosted on our own servers or not
    online. Buy it through `purchaseExtra`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCleaner]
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
) -> Error | SiteCleaner | None:
    """Read a site's Site Cleaner state.

     The Site Cleaner (`site_cleaner`, s1014 B01, docs/1081 §7) for this site: whether the add-on is on
    sale to the organisation and active on the account (one subscription cleans every website), its
    prices in the caller's currency (`site_cleaner` monthly, `site_cleaner_yearly` yearly), the
    scheduled clean, the latest scan (the free preview, with every item that could go), the job in
    flight and the recent jobs. `supported` is false for a site not hosted on our own servers or not
    online. Buy it through `purchaseExtra`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCleaner
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
