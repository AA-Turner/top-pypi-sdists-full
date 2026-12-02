from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_quota import SiteQuota
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/quota".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteQuota | None:
    if response.status_code == 200:
        response_200 = SiteQuota.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteQuota]:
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
) -> Response[Error | SiteQuota]:
    """Get a site's enforced disk and inode ceilings, and its usage against them.

     The limits the platform **actually enforces** on this site and what it is using against them. On our
    own fleet the disk and inode caps are a real, kernel-enforced `setquota` applied at provision time
    (ADR 0013 §5), and until this endpoint they were applied and exposed nowhere — a site could hit an
    inode or disk cap and the customer's only signal was writes beginning to fail.

    Every field is nullable and each `null` is meaningful. A `null` **limit** means no ceiling is
    enforced — never "unlimited" as a selling point and never "we did not look". `db_limit_mb` is `null`
    on every box we operate: MySQL Governor is not installed and an account's MySQL datadir lives
    outside its home, so no quota reaches it; database size is therefore reported as usage with no cap
    rather than a limit we do not apply.

    A site whose platform reports no ceilings at all answers `200` with every field `null`, **not**
    `404` — "we do not cap this" is a real answer. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteQuota]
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
) -> Error | SiteQuota | None:
    """Get a site's enforced disk and inode ceilings, and its usage against them.

     The limits the platform **actually enforces** on this site and what it is using against them. On our
    own fleet the disk and inode caps are a real, kernel-enforced `setquota` applied at provision time
    (ADR 0013 §5), and until this endpoint they were applied and exposed nowhere — a site could hit an
    inode or disk cap and the customer's only signal was writes beginning to fail.

    Every field is nullable and each `null` is meaningful. A `null` **limit** means no ceiling is
    enforced — never "unlimited" as a selling point and never "we did not look". `db_limit_mb` is `null`
    on every box we operate: MySQL Governor is not installed and an account's MySQL datadir lives
    outside its home, so no quota reaches it; database size is therefore reported as usage with no cap
    rather than a limit we do not apply.

    A site whose platform reports no ceilings at all answers `200` with every field `null`, **not**
    `404` — "we do not cap this" is a real answer. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteQuota
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteQuota]:
    """Get a site's enforced disk and inode ceilings, and its usage against them.

     The limits the platform **actually enforces** on this site and what it is using against them. On our
    own fleet the disk and inode caps are a real, kernel-enforced `setquota` applied at provision time
    (ADR 0013 §5), and until this endpoint they were applied and exposed nowhere — a site could hit an
    inode or disk cap and the customer's only signal was writes beginning to fail.

    Every field is nullable and each `null` is meaningful. A `null` **limit** means no ceiling is
    enforced — never "unlimited" as a selling point and never "we did not look". `db_limit_mb` is `null`
    on every box we operate: MySQL Governor is not installed and an account's MySQL datadir lives
    outside its home, so no quota reaches it; database size is therefore reported as usage with no cap
    rather than a limit we do not apply.

    A site whose platform reports no ceilings at all answers `200` with every field `null`, **not**
    `404` — "we do not cap this" is a real answer. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteQuota]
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
) -> Error | SiteQuota | None:
    """Get a site's enforced disk and inode ceilings, and its usage against them.

     The limits the platform **actually enforces** on this site and what it is using against them. On our
    own fleet the disk and inode caps are a real, kernel-enforced `setquota` applied at provision time
    (ADR 0013 §5), and until this endpoint they were applied and exposed nowhere — a site could hit an
    inode or disk cap and the customer's only signal was writes beginning to fail.

    Every field is nullable and each `null` is meaningful. A `null` **limit** means no ceiling is
    enforced — never "unlimited" as a selling point and never "we did not look". `db_limit_mb` is `null`
    on every box we operate: MySQL Governor is not installed and an account's MySQL datadir lives
    outside its home, so no quota reaches it; database size is therefore reported as usage with no cap
    rather than a limit we do not apply.

    A site whose platform reports no ceilings at all answers `200` with every field `null`, **not**
    `404` — "we do not cap this" is a real answer. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteQuota
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
