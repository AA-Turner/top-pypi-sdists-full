from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_ai_budget import PlatformAiBudget
from ...models.platform_ai_budget_change import PlatformAiBudgetChange
from ...types import Response


def _get_kwargs(
    *,
    body: PlatformAiBudgetChange,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/ai/budget",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformAiBudget | None:
    if response.status_code == 200:
        response_200 = PlatformAiBudget.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | PlatformAiBudget]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PlatformAiBudgetChange,
) -> Response[Error | PlatformAiBudget]:
    """Change what the platform's own AI work may spend.

     Raises or lowers the platform's AI ceiling **without a deploy**. Owner ruling 2026-08-18: the budget
    must be adjustable in admin, because a ceiling you cannot raise at the moment it stops you is a
    ceiling that takes the feature down until somebody ships. The saved row wins over the environment
    variable, which remains the fallback for an estate that has never saved one.

    `hourly_usd_micros` is the runaway brake. A daily cap alone is a poor guard: a loop burns the whole
    day in minutes and the only response is to switch the feature off until midnight, costing the money
    *and* the availability. An hourly sub-cap bounds the same loop to one slice and recovers at the top
    of the hour. An hourly value above the daily one is refused rather than clamped — it would not be a
    brake.

    Requires `platform.agent.authority`, the same key as promoting a rung: deciding how much the
    platform's AI may spend is the same level of trust as deciding what it may do unattended. Every
    change is written to the `agent:` audit stream with its author.

    Args:
        body (PlatformAiBudgetChange): ⛔ Micros, never dollars — §2.8 forbids a float in the money
            path, and "$100.00" arriving as 99.99999999 is exactly that drift. The screen converts for
            display; the contract stays integer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformAiBudget]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PlatformAiBudgetChange,
) -> Error | PlatformAiBudget | None:
    """Change what the platform's own AI work may spend.

     Raises or lowers the platform's AI ceiling **without a deploy**. Owner ruling 2026-08-18: the budget
    must be adjustable in admin, because a ceiling you cannot raise at the moment it stops you is a
    ceiling that takes the feature down until somebody ships. The saved row wins over the environment
    variable, which remains the fallback for an estate that has never saved one.

    `hourly_usd_micros` is the runaway brake. A daily cap alone is a poor guard: a loop burns the whole
    day in minutes and the only response is to switch the feature off until midnight, costing the money
    *and* the availability. An hourly sub-cap bounds the same loop to one slice and recovers at the top
    of the hour. An hourly value above the daily one is refused rather than clamped — it would not be a
    brake.

    Requires `platform.agent.authority`, the same key as promoting a rung: deciding how much the
    platform's AI may spend is the same level of trust as deciding what it may do unattended. Every
    change is written to the `agent:` audit stream with its author.

    Args:
        body (PlatformAiBudgetChange): ⛔ Micros, never dollars — §2.8 forbids a float in the money
            path, and "$100.00" arriving as 99.99999999 is exactly that drift. The screen converts for
            display; the contract stays integer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformAiBudget
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PlatformAiBudgetChange,
) -> Response[Error | PlatformAiBudget]:
    """Change what the platform's own AI work may spend.

     Raises or lowers the platform's AI ceiling **without a deploy**. Owner ruling 2026-08-18: the budget
    must be adjustable in admin, because a ceiling you cannot raise at the moment it stops you is a
    ceiling that takes the feature down until somebody ships. The saved row wins over the environment
    variable, which remains the fallback for an estate that has never saved one.

    `hourly_usd_micros` is the runaway brake. A daily cap alone is a poor guard: a loop burns the whole
    day in minutes and the only response is to switch the feature off until midnight, costing the money
    *and* the availability. An hourly sub-cap bounds the same loop to one slice and recovers at the top
    of the hour. An hourly value above the daily one is refused rather than clamped — it would not be a
    brake.

    Requires `platform.agent.authority`, the same key as promoting a rung: deciding how much the
    platform's AI may spend is the same level of trust as deciding what it may do unattended. Every
    change is written to the `agent:` audit stream with its author.

    Args:
        body (PlatformAiBudgetChange): ⛔ Micros, never dollars — §2.8 forbids a float in the money
            path, and "$100.00" arriving as 99.99999999 is exactly that drift. The screen converts for
            display; the contract stays integer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformAiBudget]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PlatformAiBudgetChange,
) -> Error | PlatformAiBudget | None:
    """Change what the platform's own AI work may spend.

     Raises or lowers the platform's AI ceiling **without a deploy**. Owner ruling 2026-08-18: the budget
    must be adjustable in admin, because a ceiling you cannot raise at the moment it stops you is a
    ceiling that takes the feature down until somebody ships. The saved row wins over the environment
    variable, which remains the fallback for an estate that has never saved one.

    `hourly_usd_micros` is the runaway brake. A daily cap alone is a poor guard: a loop burns the whole
    day in minutes and the only response is to switch the feature off until midnight, costing the money
    *and* the availability. An hourly sub-cap bounds the same loop to one slice and recovers at the top
    of the hour. An hourly value above the daily one is refused rather than clamped — it would not be a
    brake.

    Requires `platform.agent.authority`, the same key as promoting a rung: deciding how much the
    platform's AI may spend is the same level of trust as deciding what it may do unattended. Every
    change is written to the `agent:` audit stream with its author.

    Args:
        body (PlatformAiBudgetChange): ⛔ Micros, never dollars — §2.8 forbids a float in the money
            path, and "$100.00" arriving as 99.99999999 is exactly that drift. The screen converts for
            display; the contract stays integer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformAiBudget
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
