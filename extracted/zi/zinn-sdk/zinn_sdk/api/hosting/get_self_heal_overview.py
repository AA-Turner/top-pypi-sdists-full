from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.self_heal_overview import SelfHealOverview
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/selfheal",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SelfHealOverview | None:
    if response.status_code == 200:
        response_200 = SelfHealOverview.from_dict(response.json())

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
) -> Response[Error | SelfHealOverview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SelfHealOverview]:
    """The self-healers at a glance — boxes, incidents, site repairs, policy.

     **Staff only** (`fleet.view`). docs/958. Every watched hosting box with its outside-in health
    (heartbeat, SSH banner, TCP 443 — all three must be silent for a box to look down), the last 50 box
    incidents, the last 7 days of site repair episodes (at most 100), the switchboard, and the watch's
    own health: `watch.lastPassAt` (the 2-minute `zinn-box-watch` pass) and `watch.canaryDown` — the
    positive control, which must be `true` (the TEST-NET canary nothing can answer must read down;
    `false` means the probe is blind and its "all up" means nothing).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SelfHealOverview]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | SelfHealOverview | None:
    """The self-healers at a glance — boxes, incidents, site repairs, policy.

     **Staff only** (`fleet.view`). docs/958. Every watched hosting box with its outside-in health
    (heartbeat, SSH banner, TCP 443 — all three must be silent for a box to look down), the last 50 box
    incidents, the last 7 days of site repair episodes (at most 100), the switchboard, and the watch's
    own health: `watch.lastPassAt` (the 2-minute `zinn-box-watch` pass) and `watch.canaryDown` — the
    positive control, which must be `true` (the TEST-NET canary nothing can answer must read down;
    `false` means the probe is blind and its "all up" means nothing).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SelfHealOverview
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SelfHealOverview]:
    """The self-healers at a glance — boxes, incidents, site repairs, policy.

     **Staff only** (`fleet.view`). docs/958. Every watched hosting box with its outside-in health
    (heartbeat, SSH banner, TCP 443 — all three must be silent for a box to look down), the last 50 box
    incidents, the last 7 days of site repair episodes (at most 100), the switchboard, and the watch's
    own health: `watch.lastPassAt` (the 2-minute `zinn-box-watch` pass) and `watch.canaryDown` — the
    positive control, which must be `true` (the TEST-NET canary nothing can answer must read down;
    `false` means the probe is blind and its "all up" means nothing).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SelfHealOverview]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | SelfHealOverview | None:
    """The self-healers at a glance — boxes, incidents, site repairs, policy.

     **Staff only** (`fleet.view`). docs/958. Every watched hosting box with its outside-in health
    (heartbeat, SSH banner, TCP 443 — all three must be silent for a box to look down), the last 50 box
    incidents, the last 7 days of site repair episodes (at most 100), the switchboard, and the watch's
    own health: `watch.lastPassAt` (the 2-minute `zinn-box-watch` pass) and `watch.canaryDown` — the
    positive control, which must be `true` (the TEST-NET canary nothing can answer must read down;
    `false` means the probe is blind and its "all up" means nothing).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SelfHealOverview
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
