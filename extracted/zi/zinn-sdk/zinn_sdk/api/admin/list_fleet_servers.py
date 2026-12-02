from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["include_retired"] = include_retired

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/servers",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> Response[Error]:
    """The **worker hosts** with per-server health (staff).

     Every **worker host** — a box that runs customer sites — with its component health (CloudLinux ·
    LiteSpeed with licence expiry · alt-PHP · KernelCare · Imunify · cloudflared · panels), ops-panel
    status and node load. A host that has not reported inside the staleness window comes back `offline`
    with every component `unknown` and null load — never the last state it happened to report, and never
    a fabricated zero. The agent processes attached to each host are a nested `agents` detail; control-
    plane agents, which serve no host, are on `listFleetAgents` and are deliberately **not** servers
    (docs/42 §4). Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        include_retired=include_retired,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> Error | None:
    """The **worker hosts** with per-server health (staff).

     Every **worker host** — a box that runs customer sites — with its component health (CloudLinux ·
    LiteSpeed with licence expiry · alt-PHP · KernelCare · Imunify · cloudflared · panels), ops-panel
    status and node load. A host that has not reported inside the staleness window comes back `offline`
    with every component `unknown` and null load — never the last state it happened to report, and never
    a fabricated zero. The agent processes attached to each host are a nested `agents` detail; control-
    plane agents, which serve no host, are on `listFleetAgents` and are deliberately **not** servers
    (docs/42 §4). Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        include_retired=include_retired,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> Response[Error]:
    """The **worker hosts** with per-server health (staff).

     Every **worker host** — a box that runs customer sites — with its component health (CloudLinux ·
    LiteSpeed with licence expiry · alt-PHP · KernelCare · Imunify · cloudflared · panels), ops-panel
    status and node load. A host that has not reported inside the staleness window comes back `offline`
    with every component `unknown` and null load — never the last state it happened to report, and never
    a fabricated zero. The agent processes attached to each host are a nested `agents` detail; control-
    plane agents, which serve no host, are on `listFleetAgents` and are deliberately **not** servers
    (docs/42 §4). Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        include_retired=include_retired,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    include_retired: bool | Unset = False,
) -> Error | None:
    """The **worker hosts** with per-server health (staff).

     Every **worker host** — a box that runs customer sites — with its component health (CloudLinux ·
    LiteSpeed with licence expiry · alt-PHP · KernelCare · Imunify · cloudflared · panels), ops-panel
    status and node load. A host that has not reported inside the staleness window comes back `offline`
    with every component `unknown` and null load — never the last state it happened to report, and never
    a fabricated zero. The agent processes attached to each host are a nested `agents` detail; control-
    plane agents, which serve no host, are on `listFleetAgents` and are deliberately **not** servers
    (docs/42 §4). Requires staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            include_retired=include_retired,
        )
    ).parsed
