from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_budget import SiteCdnBudget
from ...models.site_cdn_budget_update import SiteCdnBudgetUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCdnBudgetUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/sites/{site_id}/cdn/budget".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: SiteCdnBudgetUpdate,
) -> Response[Error | SiteCdnBudget]:
    """Set this site's metered CDN spend ceiling.

     `cap_minor: 0` means **no per-site ceiling** — the account cap alone applies — and is the default.
    Any other value must be at least the platform minimum; a cap of a few cents is a site that pauses on
    its first visitor and reads as broken hosting rather than as a budget working.

    Raising the cap above what the site has already spent **resumes** it. Leaving it paused would
    require a second, undiscoverable action and would read as the setting not working. A site paused by
    staff is not resumed by this — that pause is not the customer's to lift. Requires
    `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnBudgetUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnBudget]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnBudgetUpdate,
) -> Error | SiteCdnBudget | None:
    """Set this site's metered CDN spend ceiling.

     `cap_minor: 0` means **no per-site ceiling** — the account cap alone applies — and is the default.
    Any other value must be at least the platform minimum; a cap of a few cents is a site that pauses on
    its first visitor and reads as broken hosting rather than as a budget working.

    Raising the cap above what the site has already spent **resumes** it. Leaving it paused would
    require a second, undiscoverable action and would read as the setting not working. A site paused by
    staff is not resumed by this — that pause is not the customer's to lift. Requires
    `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnBudgetUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnBudget
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnBudgetUpdate,
) -> Response[Error | SiteCdnBudget]:
    """Set this site's metered CDN spend ceiling.

     `cap_minor: 0` means **no per-site ceiling** — the account cap alone applies — and is the default.
    Any other value must be at least the platform minimum; a cap of a few cents is a site that pauses on
    its first visitor and reads as broken hosting rather than as a budget working.

    Raising the cap above what the site has already spent **resumes** it. Leaving it paused would
    require a second, undiscoverable action and would read as the setting not working. A site paused by
    staff is not resumed by this — that pause is not the customer's to lift. Requires
    `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnBudgetUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnBudget]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnBudgetUpdate,
) -> Error | SiteCdnBudget | None:
    """Set this site's metered CDN spend ceiling.

     `cap_minor: 0` means **no per-site ceiling** — the account cap alone applies — and is the default.
    Any other value must be at least the platform minimum; a cap of a few cents is a site that pauses on
    its first visitor and reads as broken hosting rather than as a budget working.

    Raising the cap above what the site has already spent **resumes** it. Leaving it paused would
    require a second, undiscoverable action and would read as the setting not working. A site paused by
    staff is not resumed by this — that pause is not the customer's to lift. Requires
    `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnBudgetUpdate):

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
            body=body,
        )
    ).parsed
