from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_fleet_worker_sizes_response_200 import ListFleetWorkerSizesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    location: str | Unset = "nbg1",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["location"] = location

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/worker-sizes",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListFleetWorkerSizesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListFleetWorkerSizesResponse200.from_dict(response.json())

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
) -> Response[Error | ListFleetWorkerSizesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    location: str | Unset = "nbg1",
) -> Response[Error | ListFleetWorkerSizesResponse200]:
    """Box sizes a worker may be built as, priced and in stock (staff).

     What to put in a size picker. Every size that may run a worker host in `location`, with its live
    monthly price and — the field that matters — whether that location can actually supply one **right
    now**.

    **The offered set is computed, never enumerated.** It is Hetzner's own catalogue filtered by
    `engine/engine/platform/worker_sizes.json`: an 8 GB / 4-core floor (CloudLinux + Imunify360 +
    LiteSpeed), x86 only, minus a small measured denial set. A typed allow-list of SKUs would be stale
    the day the vendor ships a type, and stale in the reassuring direction — a size we could have used
    merely absent, looking like a deliberate choice.

    **ARM is excluded structurally and this is not tidiness.** `cax21` is 4 cores / 8 GB exactly like
    `cx33` and costs about the same, so it reads as a sane pick from any size table — and CloudLinux,
    LiteSpeed Enterprise and Imunify360 are x86_64 only. A worker on it provisions clean, reports
    `running`, and never converges, failing inside a 15-minute Ansible run nobody is watching.

    **Out-of-stock sizes are returned with `available: false` rather than omitted**, because "cx43
    exists and Nuremberg has none today" is more useful than an unexplained absence. `recommended` is
    the cheapest size actually in stock — derived from live prices, never typed, so a new cheaper type
    is adopted on its own.

    **503, never an empty list, when the vendor cannot be read.** An empty picker and an unreadable
    vendor look identical on screen and only one of them means "there is nothing to choose". Requires
    staff + `fleet.view`.

    Args:
        location (str | Unset):  Default: 'nbg1'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListFleetWorkerSizesResponse200]
    """

    kwargs = _get_kwargs(
        location=location,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    location: str | Unset = "nbg1",
) -> Error | ListFleetWorkerSizesResponse200 | None:
    """Box sizes a worker may be built as, priced and in stock (staff).

     What to put in a size picker. Every size that may run a worker host in `location`, with its live
    monthly price and — the field that matters — whether that location can actually supply one **right
    now**.

    **The offered set is computed, never enumerated.** It is Hetzner's own catalogue filtered by
    `engine/engine/platform/worker_sizes.json`: an 8 GB / 4-core floor (CloudLinux + Imunify360 +
    LiteSpeed), x86 only, minus a small measured denial set. A typed allow-list of SKUs would be stale
    the day the vendor ships a type, and stale in the reassuring direction — a size we could have used
    merely absent, looking like a deliberate choice.

    **ARM is excluded structurally and this is not tidiness.** `cax21` is 4 cores / 8 GB exactly like
    `cx33` and costs about the same, so it reads as a sane pick from any size table — and CloudLinux,
    LiteSpeed Enterprise and Imunify360 are x86_64 only. A worker on it provisions clean, reports
    `running`, and never converges, failing inside a 15-minute Ansible run nobody is watching.

    **Out-of-stock sizes are returned with `available: false` rather than omitted**, because "cx43
    exists and Nuremberg has none today" is more useful than an unexplained absence. `recommended` is
    the cheapest size actually in stock — derived from live prices, never typed, so a new cheaper type
    is adopted on its own.

    **503, never an empty list, when the vendor cannot be read.** An empty picker and an unreadable
    vendor look identical on screen and only one of them means "there is nothing to choose". Requires
    staff + `fleet.view`.

    Args:
        location (str | Unset):  Default: 'nbg1'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListFleetWorkerSizesResponse200
    """

    return sync_detailed(
        client=client,
        location=location,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    location: str | Unset = "nbg1",
) -> Response[Error | ListFleetWorkerSizesResponse200]:
    """Box sizes a worker may be built as, priced and in stock (staff).

     What to put in a size picker. Every size that may run a worker host in `location`, with its live
    monthly price and — the field that matters — whether that location can actually supply one **right
    now**.

    **The offered set is computed, never enumerated.** It is Hetzner's own catalogue filtered by
    `engine/engine/platform/worker_sizes.json`: an 8 GB / 4-core floor (CloudLinux + Imunify360 +
    LiteSpeed), x86 only, minus a small measured denial set. A typed allow-list of SKUs would be stale
    the day the vendor ships a type, and stale in the reassuring direction — a size we could have used
    merely absent, looking like a deliberate choice.

    **ARM is excluded structurally and this is not tidiness.** `cax21` is 4 cores / 8 GB exactly like
    `cx33` and costs about the same, so it reads as a sane pick from any size table — and CloudLinux,
    LiteSpeed Enterprise and Imunify360 are x86_64 only. A worker on it provisions clean, reports
    `running`, and never converges, failing inside a 15-minute Ansible run nobody is watching.

    **Out-of-stock sizes are returned with `available: false` rather than omitted**, because "cx43
    exists and Nuremberg has none today" is more useful than an unexplained absence. `recommended` is
    the cheapest size actually in stock — derived from live prices, never typed, so a new cheaper type
    is adopted on its own.

    **503, never an empty list, when the vendor cannot be read.** An empty picker and an unreadable
    vendor look identical on screen and only one of them means "there is nothing to choose". Requires
    staff + `fleet.view`.

    Args:
        location (str | Unset):  Default: 'nbg1'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListFleetWorkerSizesResponse200]
    """

    kwargs = _get_kwargs(
        location=location,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    location: str | Unset = "nbg1",
) -> Error | ListFleetWorkerSizesResponse200 | None:
    """Box sizes a worker may be built as, priced and in stock (staff).

     What to put in a size picker. Every size that may run a worker host in `location`, with its live
    monthly price and — the field that matters — whether that location can actually supply one **right
    now**.

    **The offered set is computed, never enumerated.** It is Hetzner's own catalogue filtered by
    `engine/engine/platform/worker_sizes.json`: an 8 GB / 4-core floor (CloudLinux + Imunify360 +
    LiteSpeed), x86 only, minus a small measured denial set. A typed allow-list of SKUs would be stale
    the day the vendor ships a type, and stale in the reassuring direction — a size we could have used
    merely absent, looking like a deliberate choice.

    **ARM is excluded structurally and this is not tidiness.** `cax21` is 4 cores / 8 GB exactly like
    `cx33` and costs about the same, so it reads as a sane pick from any size table — and CloudLinux,
    LiteSpeed Enterprise and Imunify360 are x86_64 only. A worker on it provisions clean, reports
    `running`, and never converges, failing inside a 15-minute Ansible run nobody is watching.

    **Out-of-stock sizes are returned with `available: false` rather than omitted**, because "cx43
    exists and Nuremberg has none today" is more useful than an unexplained absence. `recommended` is
    the cheapest size actually in stock — derived from live prices, never typed, so a new cheaper type
    is adopted on its own.

    **503, never an empty list, when the vendor cannot be read.** An empty picker and an unreadable
    vendor look identical on screen and only one of them means "there is nothing to choose". Requires
    staff + `fleet.view`.

    Args:
        location (str | Unset):  Default: 'nbg1'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListFleetWorkerSizesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            location=location,
        )
    ).parsed
