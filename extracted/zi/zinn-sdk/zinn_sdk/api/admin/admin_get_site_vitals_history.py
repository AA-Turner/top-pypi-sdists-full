from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_vitals_history import SiteVitalsHistory
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    days: int | Unset = 90,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/sites/{site_id}/vitals/history".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteVitalsHistory | None:
    if response.status_code == 200:
        response_200 = SiteVitalsHistory.from_dict(response.json())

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
) -> Response[Error | SiteVitalsHistory]:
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
    days: int | Unset = 90,
) -> Response[Error | SiteVitalsHistory]:
    """Get ANY site's speed history and change timeline (staff).

     The same payload as `getSiteVitalsHistory`, for **any** site on the platform. Staff previously had a
    "type a URL, get a score" tool and no way at all to look at a customer's trend — which is the first
    thing anyone does on a "my site got slow" ticket.

    **A separate operation rather than a flag**, for the same reason the staff on-demand check is
    separate from the customer one: the customer endpoint resolves the site inside the caller's own org
    tree and can never see outside it, while this one can see everything. That is a different
    authorisation question and must not be a boolean inside the same code path.

    **Audit-logged** (`observability.vitals.history`). Reading a customer's telemetry is a privileged
    cross-tenant action; it is a read, so it is recorded rather than refused — but it is recorded.

    Returns `owner: platform` opportunities as well, which is the only place our own TTFB findings are
    visible to anyone. Requires `platform.observability.read`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 90.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteVitalsHistory]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 90,
) -> Error | SiteVitalsHistory | None:
    """Get ANY site's speed history and change timeline (staff).

     The same payload as `getSiteVitalsHistory`, for **any** site on the platform. Staff previously had a
    "type a URL, get a score" tool and no way at all to look at a customer's trend — which is the first
    thing anyone does on a "my site got slow" ticket.

    **A separate operation rather than a flag**, for the same reason the staff on-demand check is
    separate from the customer one: the customer endpoint resolves the site inside the caller's own org
    tree and can never see outside it, while this one can see everything. That is a different
    authorisation question and must not be a boolean inside the same code path.

    **Audit-logged** (`observability.vitals.history`). Reading a customer's telemetry is a privileged
    cross-tenant action; it is a read, so it is recorded rather than refused — but it is recorded.

    Returns `owner: platform` opportunities as well, which is the only place our own TTFB findings are
    visible to anyone. Requires `platform.observability.read`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 90.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteVitalsHistory
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 90,
) -> Response[Error | SiteVitalsHistory]:
    """Get ANY site's speed history and change timeline (staff).

     The same payload as `getSiteVitalsHistory`, for **any** site on the platform. Staff previously had a
    "type a URL, get a score" tool and no way at all to look at a customer's trend — which is the first
    thing anyone does on a "my site got slow" ticket.

    **A separate operation rather than a flag**, for the same reason the staff on-demand check is
    separate from the customer one: the customer endpoint resolves the site inside the caller's own org
    tree and can never see outside it, while this one can see everything. That is a different
    authorisation question and must not be a boolean inside the same code path.

    **Audit-logged** (`observability.vitals.history`). Reading a customer's telemetry is a privileged
    cross-tenant action; it is a read, so it is recorded rather than refused — but it is recorded.

    Returns `owner: platform` opportunities as well, which is the only place our own TTFB findings are
    visible to anyone. Requires `platform.observability.read`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 90.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteVitalsHistory]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 90,
) -> Error | SiteVitalsHistory | None:
    """Get ANY site's speed history and change timeline (staff).

     The same payload as `getSiteVitalsHistory`, for **any** site on the platform. Staff previously had a
    "type a URL, get a score" tool and no way at all to look at a customer's trend — which is the first
    thing anyone does on a "my site got slow" ticket.

    **A separate operation rather than a flag**, for the same reason the staff on-demand check is
    separate from the customer one: the customer endpoint resolves the site inside the caller's own org
    tree and can never see outside it, while this one can see everything. That is a different
    authorisation question and must not be a boolean inside the same code path.

    **Audit-logged** (`observability.vitals.history`). Reading a customer's telemetry is a privileged
    cross-tenant action; it is a read, so it is recorded rather than refused — but it is recorded.

    Returns `owner: platform` opportunities as well, which is the only place our own TTFB findings are
    visible to anyone. Requires `platform.observability.read`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 90.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteVitalsHistory
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            days=days,
        )
    ).parsed
