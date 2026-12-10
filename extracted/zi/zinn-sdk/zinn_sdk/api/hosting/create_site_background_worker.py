from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_background_worker import SiteBackgroundWorker
from ...models.site_background_worker_write import SiteBackgroundWorkerWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteBackgroundWorkerWrite | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/background-workers".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBackgroundWorker | None:
    if response.status_code == 201:
        response_201 = SiteBackgroundWorker.from_dict(response.json())

        return response_201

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
) -> Response[Error | SiteBackgroundWorker]:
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
    body: SiteBackgroundWorkerWrite | Unset = UNSET,
) -> Response[Error | SiteBackgroundWorker]:
    """Start a queue worker on a Laravel site.

     Adds a worker for one queue (default `default`; letters, digits, `_`, `-`, `.`, up to five comma-
    separated names). The worker is a panel scheduled task that starts `queue:work` every 5 minutes
    under `flock`, so one worker runs per queue and a crashed one is back within 5 minutes; change, run,
    read the output of or remove it with the scheduled-task endpoints using the returned `id`. Refused
    with a `503` on a site with no Laravel app and a `422` for a bad or duplicate queue, 5 workers, or
    any scheduled task refusal. Audited as `site.worker.created`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBackgroundWorkerWrite | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackgroundWorker]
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
    body: SiteBackgroundWorkerWrite | Unset = UNSET,
) -> Error | SiteBackgroundWorker | None:
    """Start a queue worker on a Laravel site.

     Adds a worker for one queue (default `default`; letters, digits, `_`, `-`, `.`, up to five comma-
    separated names). The worker is a panel scheduled task that starts `queue:work` every 5 minutes
    under `flock`, so one worker runs per queue and a crashed one is back within 5 minutes; change, run,
    read the output of or remove it with the scheduled-task endpoints using the returned `id`. Refused
    with a `503` on a site with no Laravel app and a `422` for a bad or duplicate queue, 5 workers, or
    any scheduled task refusal. Audited as `site.worker.created`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBackgroundWorkerWrite | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackgroundWorker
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
    body: SiteBackgroundWorkerWrite | Unset = UNSET,
) -> Response[Error | SiteBackgroundWorker]:
    """Start a queue worker on a Laravel site.

     Adds a worker for one queue (default `default`; letters, digits, `_`, `-`, `.`, up to five comma-
    separated names). The worker is a panel scheduled task that starts `queue:work` every 5 minutes
    under `flock`, so one worker runs per queue and a crashed one is back within 5 minutes; change, run,
    read the output of or remove it with the scheduled-task endpoints using the returned `id`. Refused
    with a `503` on a site with no Laravel app and a `422` for a bad or duplicate queue, 5 workers, or
    any scheduled task refusal. Audited as `site.worker.created`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBackgroundWorkerWrite | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBackgroundWorker]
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
    body: SiteBackgroundWorkerWrite | Unset = UNSET,
) -> Error | SiteBackgroundWorker | None:
    """Start a queue worker on a Laravel site.

     Adds a worker for one queue (default `default`; letters, digits, `_`, `-`, `.`, up to five comma-
    separated names). The worker is a panel scheduled task that starts `queue:work` every 5 minutes
    under `flock`, so one worker runs per queue and a crashed one is back within 5 minutes; change, run,
    read the output of or remove it with the scheduled-task endpoints using the returned `id`. Refused
    with a `503` on a site with no Laravel app and a `422` for a bad or duplicate queue, 5 workers, or
    any scheduled task refusal. Audited as `site.worker.created`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBackgroundWorkerWrite | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBackgroundWorker
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
