from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_translation_refresh import SiteTranslationRefresh
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/translation/refresh".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTranslationRefresh | None:
    if response.status_code == 202:
        response_202 = SiteTranslationRefresh.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = SiteTranslationRefresh.from_dict(response.json())

        return response_402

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
) -> Response[Error | SiteTranslationRefresh]:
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
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteTranslationRefresh]:
    """Read the site again now, rather than waiting for the next pass.

     Re-reads the site's pages and posts and registers anything new or changed. The sweep does this on
    its own cadence; this is the button for a customer who has just published something and wants it
    translated now.

    **This is a point of spend**, so it asks good standing (`CLAUDE.md` §2.46) and the tier allowance
    before it reads anything. A `402` means the account is on hold — the body says so and says that it
    resumes automatically — or that the site now holds more words than the tier covers, with both
    numbers.

    Idempotent in the way that matters: content already registered at the same hash is a no-op that
    marks nothing stale and translates nothing again, so pressing the button twice costs nothing.
    Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationRefresh]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteTranslationRefresh | None:
    """Read the site again now, rather than waiting for the next pass.

     Re-reads the site's pages and posts and registers anything new or changed. The sweep does this on
    its own cadence; this is the button for a customer who has just published something and wants it
    translated now.

    **This is a point of spend**, so it asks good standing (`CLAUDE.md` §2.46) and the tier allowance
    before it reads anything. A `402` means the account is on hold — the body says so and says that it
    resumes automatically — or that the site now holds more words than the tier covers, with both
    numbers.

    Idempotent in the way that matters: content already registered at the same hash is a no-op that
    marks nothing stale and translates nothing again, so pressing the button twice costs nothing.
    Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationRefresh
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteTranslationRefresh]:
    """Read the site again now, rather than waiting for the next pass.

     Re-reads the site's pages and posts and registers anything new or changed. The sweep does this on
    its own cadence; this is the button for a customer who has just published something and wants it
    translated now.

    **This is a point of spend**, so it asks good standing (`CLAUDE.md` §2.46) and the tier allowance
    before it reads anything. A `402` means the account is on hold — the body says so and says that it
    resumes automatically — or that the site now holds more words than the tier covers, with both
    numbers.

    Idempotent in the way that matters: content already registered at the same hash is a no-op that
    marks nothing stale and translates nothing again, so pressing the button twice costs nothing.
    Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationRefresh]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteTranslationRefresh | None:
    """Read the site again now, rather than waiting for the next pass.

     Re-reads the site's pages and posts and registers anything new or changed. The sweep does this on
    its own cadence; this is the button for a customer who has just published something and wants it
    translated now.

    **This is a point of spend**, so it asks good standing (`CLAUDE.md` §2.46) and the tier allowance
    before it reads anything. A `402` means the account is on hold — the body says so and says that it
    resumes automatically — or that the site now holds more words than the tier covers, with both
    numbers.

    Idempotent in the way that matters: content already registered at the same hash is a no-op that
    marks nothing stale and translates nothing again, so pressing the button twice costs nothing.
    Requires `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationRefresh
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            idempotency_key=idempotency_key,
        )
    ).parsed
