from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_seo_settings import SiteSeoSettings
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/seo-settings".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteSeoSettings | None:
    if response.status_code == 200:
        response_200 = SiteSeoSettings.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteSeoSettings]:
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
) -> Response[Error | SiteSeoSettings]:
    """How often this site's SEO metrics are checked, and what is shown.

     The schedule this site is checked on, which providers are asked, which metrics are rendered, and —
    importantly — **who is paying** for the checks.

    `funding` is the field to read before showing anything else. `own_key` means the checks run on a key
    you connected, against your own quota, and cost nothing here. `platform` means they run on Zinn®'s
    own accounts under your plan or add-on. `none` means no check can currently run, and `reason` says
    what to do about it.

    A site that has never been configured answers with the account defaults rather than 404 — there is
    nothing to create before this can be read.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSeoSettings]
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
) -> Error | SiteSeoSettings | None:
    """How often this site's SEO metrics are checked, and what is shown.

     The schedule this site is checked on, which providers are asked, which metrics are rendered, and —
    importantly — **who is paying** for the checks.

    `funding` is the field to read before showing anything else. `own_key` means the checks run on a key
    you connected, against your own quota, and cost nothing here. `platform` means they run on Zinn®'s
    own accounts under your plan or add-on. `none` means no check can currently run, and `reason` says
    what to do about it.

    A site that has never been configured answers with the account defaults rather than 404 — there is
    nothing to create before this can be read.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSeoSettings
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSeoSettings]:
    """How often this site's SEO metrics are checked, and what is shown.

     The schedule this site is checked on, which providers are asked, which metrics are rendered, and —
    importantly — **who is paying** for the checks.

    `funding` is the field to read before showing anything else. `own_key` means the checks run on a key
    you connected, against your own quota, and cost nothing here. `platform` means they run on Zinn®'s
    own accounts under your plan or add-on. `none` means no check can currently run, and `reason` says
    what to do about it.

    A site that has never been configured answers with the account defaults rather than 404 — there is
    nothing to create before this can be read.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSeoSettings]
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
) -> Error | SiteSeoSettings | None:
    """How often this site's SEO metrics are checked, and what is shown.

     The schedule this site is checked on, which providers are asked, which metrics are rendered, and —
    importantly — **who is paying** for the checks.

    `funding` is the field to read before showing anything else. `own_key` means the checks run on a key
    you connected, against your own quota, and cost nothing here. `platform` means they run on Zinn®'s
    own accounts under your plan or add-on. `none` means no check can currently run, and `reason` says
    what to do about it.

    A site that has never been configured answers with the account defaults rather than 404 — there is
    nothing to create before this can be read.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSeoSettings
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
