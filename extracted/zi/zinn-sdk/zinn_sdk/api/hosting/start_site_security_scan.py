from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_security import SiteSecurity
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/security/scan".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteSecurity | None:
    if response.status_code == 202:
        response_202 = SiteSecurity.from_dict(response.json())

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
) -> Response[Error | SiteSecurity]:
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
) -> Response[Error | SiteSecurity]:
    """Scan a site for malware now.

     Queues an on-demand scan and answers `202` with the site's state, which will read `scanning` once
    the workflow starts. Gated on `sites.view`, not on a write key: asking for a fresh scan of your own
    site changes nothing about it, and it is the first thing a worried customer does.

    **Concurrency is bounded by the workflow id, which is per site.** A second request while a scan is
    running is still a `202` — a scan of this site *is* in progress, which is what was asked for — and
    no second scan of the same document root starts.

    `422` when the site is not running (a suspended or still-provisioning site has no document root to
    scan). `503` when the durable-execution service is unreachable: answering `202` there would flip the
    card to *scanning…* for a scan that was never started, and the customer would watch a spinner for
    hours.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecurity]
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
) -> Error | SiteSecurity | None:
    """Scan a site for malware now.

     Queues an on-demand scan and answers `202` with the site's state, which will read `scanning` once
    the workflow starts. Gated on `sites.view`, not on a write key: asking for a fresh scan of your own
    site changes nothing about it, and it is the first thing a worried customer does.

    **Concurrency is bounded by the workflow id, which is per site.** A second request while a scan is
    running is still a `202` — a scan of this site *is* in progress, which is what was asked for — and
    no second scan of the same document root starts.

    `422` when the site is not running (a suspended or still-provisioning site has no document root to
    scan). `503` when the durable-execution service is unreachable: answering `202` there would flip the
    card to *scanning…* for a scan that was never started, and the customer would watch a spinner for
    hours.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecurity
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSecurity]:
    """Scan a site for malware now.

     Queues an on-demand scan and answers `202` with the site's state, which will read `scanning` once
    the workflow starts. Gated on `sites.view`, not on a write key: asking for a fresh scan of your own
    site changes nothing about it, and it is the first thing a worried customer does.

    **Concurrency is bounded by the workflow id, which is per site.** A second request while a scan is
    running is still a `202` — a scan of this site *is* in progress, which is what was asked for — and
    no second scan of the same document root starts.

    `422` when the site is not running (a suspended or still-provisioning site has no document root to
    scan). `503` when the durable-execution service is unreachable: answering `202` there would flip the
    card to *scanning…* for a scan that was never started, and the customer would watch a spinner for
    hours.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecurity]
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
) -> Error | SiteSecurity | None:
    """Scan a site for malware now.

     Queues an on-demand scan and answers `202` with the site's state, which will read `scanning` once
    the workflow starts. Gated on `sites.view`, not on a write key: asking for a fresh scan of your own
    site changes nothing about it, and it is the first thing a worried customer does.

    **Concurrency is bounded by the workflow id, which is per site.** A second request while a scan is
    running is still a `202` — a scan of this site *is* in progress, which is what was asked for — and
    no second scan of the same document root starts.

    `422` when the site is not running (a suspended or still-provisioning site has no document root to
    scan). `503` when the durable-execution service is unreachable: answering `202` there would flip the
    card to *scanning…* for a scan that was never started, and the customer would watch a spinner for
    hours.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecurity
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
