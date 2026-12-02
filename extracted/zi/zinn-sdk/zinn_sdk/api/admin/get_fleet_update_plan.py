from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_update_plan import FleetUpdatePlan
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/updates/plan",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetUpdatePlan | None:
    if response.status_code == 200:
        response_200 = FleetUpdatePlan.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FleetUpdatePlan]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FleetUpdatePlan]:
    """What the update agent will do next, and why not sooner (staff).

     The counterpart to `/v1/admin/fleet/updates`, which is the past. This is the plan: the maintenance
    window and whether it is open, the box the wave would touch on the next tick, the sentence
    explaining why it will touch nothing if it will not, and — per box — how many components it could
    install, which ones, when it last answered, whether anything records a way to put it back, and how
    many times each apply has failed in a row. Every one of those facts already existed and none of them
    was on a screen, because each lives somewhere different and nothing joined them: on 2026-09-12 one
    worker had failed thirty consecutive LiteSpeed upgrades and another sat 58 packages behind, while
    the wave correctly reported itself unblocked and the timeline showed rows reading `proposed`.
    `pending_count` is **nullable** and the distinction is load-bearing — `null` means the box has never
    returned a readable update check, `0` means it answered and has nothing pending. A pure read:
    opening this page can never cause a box to be patched. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetUpdatePlan]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | FleetUpdatePlan | None:
    """What the update agent will do next, and why not sooner (staff).

     The counterpart to `/v1/admin/fleet/updates`, which is the past. This is the plan: the maintenance
    window and whether it is open, the box the wave would touch on the next tick, the sentence
    explaining why it will touch nothing if it will not, and — per box — how many components it could
    install, which ones, when it last answered, whether anything records a way to put it back, and how
    many times each apply has failed in a row. Every one of those facts already existed and none of them
    was on a screen, because each lives somewhere different and nothing joined them: on 2026-09-12 one
    worker had failed thirty consecutive LiteSpeed upgrades and another sat 58 packages behind, while
    the wave correctly reported itself unblocked and the timeline showed rows reading `proposed`.
    `pending_count` is **nullable** and the distinction is load-bearing — `null` means the box has never
    returned a readable update check, `0` means it answered and has nothing pending. A pure read:
    opening this page can never cause a box to be patched. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetUpdatePlan
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FleetUpdatePlan]:
    """What the update agent will do next, and why not sooner (staff).

     The counterpart to `/v1/admin/fleet/updates`, which is the past. This is the plan: the maintenance
    window and whether it is open, the box the wave would touch on the next tick, the sentence
    explaining why it will touch nothing if it will not, and — per box — how many components it could
    install, which ones, when it last answered, whether anything records a way to put it back, and how
    many times each apply has failed in a row. Every one of those facts already existed and none of them
    was on a screen, because each lives somewhere different and nothing joined them: on 2026-09-12 one
    worker had failed thirty consecutive LiteSpeed upgrades and another sat 58 packages behind, while
    the wave correctly reported itself unblocked and the timeline showed rows reading `proposed`.
    `pending_count` is **nullable** and the distinction is load-bearing — `null` means the box has never
    returned a readable update check, `0` means it answered and has nothing pending. A pure read:
    opening this page can never cause a box to be patched. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetUpdatePlan]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | FleetUpdatePlan | None:
    """What the update agent will do next, and why not sooner (staff).

     The counterpart to `/v1/admin/fleet/updates`, which is the past. This is the plan: the maintenance
    window and whether it is open, the box the wave would touch on the next tick, the sentence
    explaining why it will touch nothing if it will not, and — per box — how many components it could
    install, which ones, when it last answered, whether anything records a way to put it back, and how
    many times each apply has failed in a row. Every one of those facts already existed and none of them
    was on a screen, because each lives somewhere different and nothing joined them: on 2026-09-12 one
    worker had failed thirty consecutive LiteSpeed upgrades and another sat 58 packages behind, while
    the wave correctly reported itself unblocked and the timeline showed rows reading `proposed`.
    `pending_count` is **nullable** and the distinction is load-bearing — `null` means the box has never
    returned a readable update check, `0` means it answered and has nothing pending. A pure read:
    opening this page can never cause a box to be patched. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetUpdatePlan
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
