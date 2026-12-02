from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_service_restart_request import SiteServiceRestartRequest
from ...models.site_service_restart_result import SiteServiceRestartResult
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteServiceRestartRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/services".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteServiceRestartResult | None:
    if response.status_code == 200:
        response_200 = SiteServiceRestartResult.from_dict(response.json())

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
) -> Response[Error | SiteServiceRestartResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SiteServiceRestartRequest,
) -> Response[Error | SiteServiceRestartResult]:
    """Restart one of this site's services, or all of them.

     **Staff only** (`sites.restart`), audit-logged, and bounded by the auto-restart loop guard — which
    counts staff restarts as well as automatic ones, because an operator hammering a service that dies
    every time is the same runaway from the box's point of view.

    Omit `service` to restart everything this site has, in dependency order: the shared daemons first
    and the site's own PHP handler last, so a bounced pool does not come back before the database it
    needs. Services carrying a `refusal` are skipped rather than attempted.

    The result of each restart is decided by **the state read back off the machine afterwards**, never
    by the vendor accepting the call. `recovered` means the service is running again; `stillDown` means
    the call worked and the service did not; and `suppressed` means the guard's budget for that service
    on that site was already spent and **nothing was asked** — that is a recorded row rather than an
    absence, because a site the platform has given up on must not look like a site that is fine.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteServiceRestartRequest): Which service to restart, or all of them.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteServiceRestartResult]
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
    client: AuthenticatedClient,
    body: SiteServiceRestartRequest,
) -> Error | SiteServiceRestartResult | None:
    """Restart one of this site's services, or all of them.

     **Staff only** (`sites.restart`), audit-logged, and bounded by the auto-restart loop guard — which
    counts staff restarts as well as automatic ones, because an operator hammering a service that dies
    every time is the same runaway from the box's point of view.

    Omit `service` to restart everything this site has, in dependency order: the shared daemons first
    and the site's own PHP handler last, so a bounced pool does not come back before the database it
    needs. Services carrying a `refusal` are skipped rather than attempted.

    The result of each restart is decided by **the state read back off the machine afterwards**, never
    by the vendor accepting the call. `recovered` means the service is running again; `stillDown` means
    the call worked and the service did not; and `suppressed` means the guard's budget for that service
    on that site was already spent and **nothing was asked** — that is a recorded row rather than an
    absence, because a site the platform has given up on must not look like a site that is fine.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteServiceRestartRequest): Which service to restart, or all of them.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteServiceRestartResult
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SiteServiceRestartRequest,
) -> Response[Error | SiteServiceRestartResult]:
    """Restart one of this site's services, or all of them.

     **Staff only** (`sites.restart`), audit-logged, and bounded by the auto-restart loop guard — which
    counts staff restarts as well as automatic ones, because an operator hammering a service that dies
    every time is the same runaway from the box's point of view.

    Omit `service` to restart everything this site has, in dependency order: the shared daemons first
    and the site's own PHP handler last, so a bounced pool does not come back before the database it
    needs. Services carrying a `refusal` are skipped rather than attempted.

    The result of each restart is decided by **the state read back off the machine afterwards**, never
    by the vendor accepting the call. `recovered` means the service is running again; `stillDown` means
    the call worked and the service did not; and `suppressed` means the guard's budget for that service
    on that site was already spent and **nothing was asked** — that is a recorded row rather than an
    absence, because a site the platform has given up on must not look like a site that is fine.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteServiceRestartRequest): Which service to restart, or all of them.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteServiceRestartResult]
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
    client: AuthenticatedClient,
    body: SiteServiceRestartRequest,
) -> Error | SiteServiceRestartResult | None:
    """Restart one of this site's services, or all of them.

     **Staff only** (`sites.restart`), audit-logged, and bounded by the auto-restart loop guard — which
    counts staff restarts as well as automatic ones, because an operator hammering a service that dies
    every time is the same runaway from the box's point of view.

    Omit `service` to restart everything this site has, in dependency order: the shared daemons first
    and the site's own PHP handler last, so a bounced pool does not come back before the database it
    needs. Services carrying a `refusal` are skipped rather than attempted.

    The result of each restart is decided by **the state read back off the machine afterwards**, never
    by the vendor accepting the call. `recovered` means the service is running again; `stillDown` means
    the call worked and the service did not; and `suppressed` means the guard's budget for that service
    on that site was already spent and **nothing was asked** — that is a recorded row rather than an
    absence, because a site the platform has given up on must not look like a site that is fine.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteServiceRestartRequest): Which service to restart, or all of them.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteServiceRestartResult
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
