from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_experiment_spec import AdsExperimentSpec
from ...models.error import Error
from ...models.start_ads_experiment_response_201 import StartAdsExperimentResponse201
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsExperimentSpec,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/experiments".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartAdsExperimentResponse201 | None:
    if response.status_code == 201:
        response_201 = StartAdsExperimentResponse201.from_dict(response.json())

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
) -> Response[Error | StartAdsExperimentResponse201]:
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
    body: AdsExperimentSpec,
) -> Response[Error | StartAdsExperimentResponse201]:
    """Start a dated budget test — kept as ONE change waiting for approval (za-193).

     Gated on `ads.manage`. Reads the chosen campaigns' budgets from Google now (one read, the caller
    waits for it) and keeps the new budgets as ONE pending change in the approval queue,
    `summary.auto_action = "experiment"`. Nothing reaches Google until a person approves it; the kill
    switches, spend ceilings and the organisation's standing still decide at send time, and an applied
    test keeps its 30-day Undo, which puts every budget back. The measured window starts the day it is
    applied; its own Temporal workflow judges it on the end day. Refusals: `422 experimentBadRequest`
    (outside the closed ranges), `422 experimentBusy` (a campaign on a shared budget, or already in a
    waiting or running test), `422 experimentGoogleOnly`, `422 needsReconnect`. The MCP tool
    `ads_experiment_create` takes this same path.

    Args:
        connection_id (UUID):
        body (AdsExperimentSpec): A dated budget test (za-193). Closed ranges; anything outside is
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartAdsExperimentResponse201]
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
    body: AdsExperimentSpec,
) -> Error | StartAdsExperimentResponse201 | None:
    """Start a dated budget test — kept as ONE change waiting for approval (za-193).

     Gated on `ads.manage`. Reads the chosen campaigns' budgets from Google now (one read, the caller
    waits for it) and keeps the new budgets as ONE pending change in the approval queue,
    `summary.auto_action = "experiment"`. Nothing reaches Google until a person approves it; the kill
    switches, spend ceilings and the organisation's standing still decide at send time, and an applied
    test keeps its 30-day Undo, which puts every budget back. The measured window starts the day it is
    applied; its own Temporal workflow judges it on the end day. Refusals: `422 experimentBadRequest`
    (outside the closed ranges), `422 experimentBusy` (a campaign on a shared budget, or already in a
    waiting or running test), `422 experimentGoogleOnly`, `422 needsReconnect`. The MCP tool
    `ads_experiment_create` takes this same path.

    Args:
        connection_id (UUID):
        body (AdsExperimentSpec): A dated budget test (za-193). Closed ranges; anything outside is
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartAdsExperimentResponse201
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
    body: AdsExperimentSpec,
) -> Response[Error | StartAdsExperimentResponse201]:
    """Start a dated budget test — kept as ONE change waiting for approval (za-193).

     Gated on `ads.manage`. Reads the chosen campaigns' budgets from Google now (one read, the caller
    waits for it) and keeps the new budgets as ONE pending change in the approval queue,
    `summary.auto_action = "experiment"`. Nothing reaches Google until a person approves it; the kill
    switches, spend ceilings and the organisation's standing still decide at send time, and an applied
    test keeps its 30-day Undo, which puts every budget back. The measured window starts the day it is
    applied; its own Temporal workflow judges it on the end day. Refusals: `422 experimentBadRequest`
    (outside the closed ranges), `422 experimentBusy` (a campaign on a shared budget, or already in a
    waiting or running test), `422 experimentGoogleOnly`, `422 needsReconnect`. The MCP tool
    `ads_experiment_create` takes this same path.

    Args:
        connection_id (UUID):
        body (AdsExperimentSpec): A dated budget test (za-193). Closed ranges; anything outside is
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartAdsExperimentResponse201]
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
    body: AdsExperimentSpec,
) -> Error | StartAdsExperimentResponse201 | None:
    """Start a dated budget test — kept as ONE change waiting for approval (za-193).

     Gated on `ads.manage`. Reads the chosen campaigns' budgets from Google now (one read, the caller
    waits for it) and keeps the new budgets as ONE pending change in the approval queue,
    `summary.auto_action = "experiment"`. Nothing reaches Google until a person approves it; the kill
    switches, spend ceilings and the organisation's standing still decide at send time, and an applied
    test keeps its 30-day Undo, which puts every budget back. The measured window starts the day it is
    applied; its own Temporal workflow judges it on the end day. Refusals: `422 experimentBadRequest`
    (outside the closed ranges), `422 experimentBusy` (a campaign on a shared budget, or already in a
    waiting or running test), `422 experimentGoogleOnly`, `422 needsReconnect`. The MCP tool
    `ads_experiment_create` takes this same path.

    Args:
        connection_id (UUID):
        body (AdsExperimentSpec): A dated budget test (za-193). Closed ranges; anything outside is
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartAdsExperimentResponse201
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
