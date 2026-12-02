from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.workflow_schedule_page import WorkflowSchedulePage
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/schedules",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WorkflowSchedulePage | None:
    if response.status_code == 200:
        response_200 = WorkflowSchedulePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | WorkflowSchedulePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WorkflowSchedulePage]:
    """List the platform's Temporal schedules.

     Every recurring workflow the platform declares (outbox drain, fulfilment sweeper, domain renewals,
    FX refresh) with its spec, paused state and recent-run health. Staff only plus
    `platform.observability.read`.

    A **paused** schedule is silent, not broken — `zinn-fx-refresh` paused means every non-USD price
    converts through a stale table while every screen still looks fine, and "renewals paused" has been a
    real state of this platform. So the paused flag is reported, never inferred.

    `last_status` / `recent_failures` come from one visibility query per schedule over its
    `TemporalScheduledById`-tagged runs. Where that cannot be read, `last_status` is `null` — reported
    as unknown rather than as zero failures.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkflowSchedulePage]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | WorkflowSchedulePage | None:
    """List the platform's Temporal schedules.

     Every recurring workflow the platform declares (outbox drain, fulfilment sweeper, domain renewals,
    FX refresh) with its spec, paused state and recent-run health. Staff only plus
    `platform.observability.read`.

    A **paused** schedule is silent, not broken — `zinn-fx-refresh` paused means every non-USD price
    converts through a stale table while every screen still looks fine, and "renewals paused" has been a
    real state of this platform. So the paused flag is reported, never inferred.

    `last_status` / `recent_failures` come from one visibility query per schedule over its
    `TemporalScheduledById`-tagged runs. Where that cannot be read, `last_status` is `null` — reported
    as unknown rather than as zero failures.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkflowSchedulePage
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WorkflowSchedulePage]:
    """List the platform's Temporal schedules.

     Every recurring workflow the platform declares (outbox drain, fulfilment sweeper, domain renewals,
    FX refresh) with its spec, paused state and recent-run health. Staff only plus
    `platform.observability.read`.

    A **paused** schedule is silent, not broken — `zinn-fx-refresh` paused means every non-USD price
    converts through a stale table while every screen still looks fine, and "renewals paused" has been a
    real state of this platform. So the paused flag is reported, never inferred.

    `last_status` / `recent_failures` come from one visibility query per schedule over its
    `TemporalScheduledById`-tagged runs. Where that cannot be read, `last_status` is `null` — reported
    as unknown rather than as zero failures.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkflowSchedulePage]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | WorkflowSchedulePage | None:
    """List the platform's Temporal schedules.

     Every recurring workflow the platform declares (outbox drain, fulfilment sweeper, domain renewals,
    FX refresh) with its spec, paused state and recent-run health. Staff only plus
    `platform.observability.read`.

    A **paused** schedule is silent, not broken — `zinn-fx-refresh` paused means every non-USD price
    converts through a stale table while every screen still looks fine, and "renewals paused" has been a
    real state of this platform. So the paused flag is reported, never inferred.

    `last_status` / `recent_failures` come from one visibility query per schedule over its
    `TemporalScheduledById`-tagged runs. Where that cannot be read, `last_status` is `null` — reported
    as unknown rather than as zero failures.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkflowSchedulePage
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
