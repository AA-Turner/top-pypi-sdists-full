from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_ads_site_guard_body import CreateAdsSiteGuardBody
from ...models.create_ads_site_guard_response_201 import CreateAdsSiteGuardResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: CreateAdsSiteGuardBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/site-guards".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateAdsSiteGuardResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateAdsSiteGuardResponse201.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreateAdsSiteGuardResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsSiteGuardBody,
) -> Response[CreateAdsSiteGuardResponse201 | Error]:
    """Guard one of the org's uptime monitors for this ad account (za-N1).

     Gated on `ads.manage`; audit action `ads.site_guard_create`. While the monitor is DOWN the enabled
    campaigns in `campaign_ids` (empty = every enabled campaign) are paused, each an ordinary change
    with its 30-day Undo through every guard a write passes (kill switches, good standing); when it is
    UP again exactly the campaigns the guard paused are re-enabled — never one the customer paused. Runs
    in Temporal on the monitor's transition, never in the request. A site already down when the guard is
    made is held at once. `422 siteGuardNoMonitor` (not one of the org's monitors) · `siteGuardExists` ·
    `siteGuardInvalid` · `siteGuardNetwork` (Google accounts only).

    Args:
        connection_id (UUID):
        body (CreateAdsSiteGuardBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsSiteGuardResponse201 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsSiteGuardBody,
) -> CreateAdsSiteGuardResponse201 | Error | None:
    """Guard one of the org's uptime monitors for this ad account (za-N1).

     Gated on `ads.manage`; audit action `ads.site_guard_create`. While the monitor is DOWN the enabled
    campaigns in `campaign_ids` (empty = every enabled campaign) are paused, each an ordinary change
    with its 30-day Undo through every guard a write passes (kill switches, good standing); when it is
    UP again exactly the campaigns the guard paused are re-enabled — never one the customer paused. Runs
    in Temporal on the monitor's transition, never in the request. A site already down when the guard is
    made is held at once. `422 siteGuardNoMonitor` (not one of the org's monitors) · `siteGuardExists` ·
    `siteGuardInvalid` · `siteGuardNetwork` (Google accounts only).

    Args:
        connection_id (UUID):
        body (CreateAdsSiteGuardBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsSiteGuardResponse201 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsSiteGuardBody,
) -> Response[CreateAdsSiteGuardResponse201 | Error]:
    """Guard one of the org's uptime monitors for this ad account (za-N1).

     Gated on `ads.manage`; audit action `ads.site_guard_create`. While the monitor is DOWN the enabled
    campaigns in `campaign_ids` (empty = every enabled campaign) are paused, each an ordinary change
    with its 30-day Undo through every guard a write passes (kill switches, good standing); when it is
    UP again exactly the campaigns the guard paused are re-enabled — never one the customer paused. Runs
    in Temporal on the monitor's transition, never in the request. A site already down when the guard is
    made is held at once. `422 siteGuardNoMonitor` (not one of the org's monitors) · `siteGuardExists` ·
    `siteGuardInvalid` · `siteGuardNetwork` (Google accounts only).

    Args:
        connection_id (UUID):
        body (CreateAdsSiteGuardBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsSiteGuardResponse201 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsSiteGuardBody,
) -> CreateAdsSiteGuardResponse201 | Error | None:
    """Guard one of the org's uptime monitors for this ad account (za-N1).

     Gated on `ads.manage`; audit action `ads.site_guard_create`. While the monitor is DOWN the enabled
    campaigns in `campaign_ids` (empty = every enabled campaign) are paused, each an ordinary change
    with its 30-day Undo through every guard a write passes (kill switches, good standing); when it is
    UP again exactly the campaigns the guard paused are re-enabled — never one the customer paused. Runs
    in Temporal on the monitor's transition, never in the request. A site already down when the guard is
    made is held at once. `422 siteGuardNoMonitor` (not one of the org's monitors) · `siteGuardExists` ·
    `siteGuardInvalid` · `siteGuardNetwork` (Google accounts only).

    Args:
        connection_id (UUID):
        body (CreateAdsSiteGuardBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsSiteGuardResponse201 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
