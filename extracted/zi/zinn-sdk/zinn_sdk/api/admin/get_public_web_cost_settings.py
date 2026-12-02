from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_public_web_cost_settings_response_200 import GetPublicWebCostSettingsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ops/public-web-cost",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetPublicWebCostSettingsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPublicWebCostSettingsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetPublicWebCostSettingsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPublicWebCostSettingsResponse200]:
    """The public website's cost alert thresholds.

     docs/815 section 8 (owner decision 171, 2026-10-12). The daily `public-web-cost-watch.yml`
    e-mails office@ once a day, naming the top routes and sources and the share spent on our
    own probes, when the public Worker's CPU passes `cpu_ms_per_day_ceiling` or rises more
    than `rise_percent` on its 7-day average, when more than `real_client_exceeded_memory`
    renders a day fail for a real client, when our own probes pass
    `probe_cpu_ms_per_day_budget`, or when the ESTIMATED month (list price) passes
    `monthly_estimate_alert_usd`. The row is created with those defaults on first read.
    Staff only (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPublicWebCostSettingsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPublicWebCostSettingsResponse200 | None:
    """The public website's cost alert thresholds.

     docs/815 section 8 (owner decision 171, 2026-10-12). The daily `public-web-cost-watch.yml`
    e-mails office@ once a day, naming the top routes and sources and the share spent on our
    own probes, when the public Worker's CPU passes `cpu_ms_per_day_ceiling` or rises more
    than `rise_percent` on its 7-day average, when more than `real_client_exceeded_memory`
    renders a day fail for a real client, when our own probes pass
    `probe_cpu_ms_per_day_budget`, or when the ESTIMATED month (list price) passes
    `monthly_estimate_alert_usd`. The row is created with those defaults on first read.
    Staff only (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPublicWebCostSettingsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPublicWebCostSettingsResponse200]:
    """The public website's cost alert thresholds.

     docs/815 section 8 (owner decision 171, 2026-10-12). The daily `public-web-cost-watch.yml`
    e-mails office@ once a day, naming the top routes and sources and the share spent on our
    own probes, when the public Worker's CPU passes `cpu_ms_per_day_ceiling` or rises more
    than `rise_percent` on its 7-day average, when more than `real_client_exceeded_memory`
    renders a day fail for a real client, when our own probes pass
    `probe_cpu_ms_per_day_budget`, or when the ESTIMATED month (list price) passes
    `monthly_estimate_alert_usd`. The row is created with those defaults on first read.
    Staff only (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPublicWebCostSettingsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPublicWebCostSettingsResponse200 | None:
    """The public website's cost alert thresholds.

     docs/815 section 8 (owner decision 171, 2026-10-12). The daily `public-web-cost-watch.yml`
    e-mails office@ once a day, naming the top routes and sources and the share spent on our
    own probes, when the public Worker's CPU passes `cpu_ms_per_day_ceiling` or rises more
    than `rise_percent` on its 7-day average, when more than `real_client_exceeded_memory`
    renders a day fail for a real client, when our own probes pass
    `probe_cpu_ms_per_day_budget`, or when the ESTIMATED month (list price) passes
    `monthly_estimate_alert_usd`. The row is created with those defaults on first read.
    Staff only (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPublicWebCostSettingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
