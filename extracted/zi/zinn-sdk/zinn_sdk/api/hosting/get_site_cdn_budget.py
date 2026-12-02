from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_budget import SiteCdnBudget
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/budget".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCdnBudget | None:
    if response.status_code == 200:
        response_200 = SiteCdnBudget.from_dict(response.json())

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
) -> Response[Error | SiteCdnBudget]:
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
) -> Response[Error | SiteCdnBudget]:
    """This site's slice of the account's metered CDN spend.

     A **per-site** ceiling, which exists so that one site cannot take the rest of an account down with
    it. With only an account-level cap, a single crawled domain spends the whole balance and every other
    site in the account stops serving — a denial of service on a customer's entire estate, triggered by
    a stranger with a scraper.

    `serving` is the honest answer to "is the CDN working right now?" and reads **both** this site's
    state and its account's, because either can pause it. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnBudget]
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
) -> Error | SiteCdnBudget | None:
    """This site's slice of the account's metered CDN spend.

     A **per-site** ceiling, which exists so that one site cannot take the rest of an account down with
    it. With only an account-level cap, a single crawled domain spends the whole balance and every other
    site in the account stops serving — a denial of service on a customer's entire estate, triggered by
    a stranger with a scraper.

    `serving` is the honest answer to "is the CDN working right now?" and reads **both** this site's
    state and its account's, because either can pause it. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnBudget
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCdnBudget]:
    """This site's slice of the account's metered CDN spend.

     A **per-site** ceiling, which exists so that one site cannot take the rest of an account down with
    it. With only an account-level cap, a single crawled domain spends the whole balance and every other
    site in the account stops serving — a denial of service on a customer's entire estate, triggered by
    a stranger with a scraper.

    `serving` is the honest answer to "is the CDN working right now?" and reads **both** this site's
    state and its account's, because either can pause it. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnBudget]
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
) -> Error | SiteCdnBudget | None:
    """This site's slice of the account's metered CDN spend.

     A **per-site** ceiling, which exists so that one site cannot take the rest of an account down with
    it. With only an account-level cap, a single crawled domain spends the whole balance and every other
    site in the account stops serving — a denial of service on a customer's entire estate, triggered by
    a stranger with a scraper.

    `serving` is the honest answer to "is the CDN working right now?" and reads **both** this site's
    state and its account's, because either can pause it. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnBudget
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
