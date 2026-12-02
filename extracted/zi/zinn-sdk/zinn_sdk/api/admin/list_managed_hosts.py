from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_managed_hosts_estate import ListManagedHostsEstate
from ...models.list_managed_hosts_ordering import ListManagedHostsOrdering
from ...models.managed_host_list import ManagedHostList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    estate: ListManagedHostsEstate | Unset = UNSET,
    ordering: ListManagedHostsOrdering | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_estate: str | Unset = UNSET
    if not isinstance(estate, Unset):
        json_estate = estate.value

    params["estate"] = json_estate

    json_ordering: str | Unset = UNSET
    if not isinstance(ordering, Unset):
        json_ordering = ordering.value

    params["ordering"] = json_ordering

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/hosts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedHostList | None:
    if response.status_code == 200:
        response_200 = ManagedHostList.from_dict(response.json())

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
) -> Response[Error | ManagedHostList]:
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
    estate: ListManagedHostsEstate | Unset = UNSET,
    ordering: ListManagedHostsOrdering | Unset = UNSET,
) -> Response[Error | ManagedHostList]:
    """Every box the update agent keeps current, with drift counted (staff).

     The update agent's estate — **not** the Servers tab. `listFleetServers` is worker hosts, the boxes
    that run customer sites; this population is every box we are responsible for keeping current: the
    workers, the six k3s nodes, the CI host and the Lighthouse runner. docs/42 §4 split `hosting.Worker`
    from the platform's own estate because Kubernetes nodes in the Servers table produced 21 dead rows
    and no real box, so a third population gets a third path rather than being folded into either. Each
    row carries what it runs (`components`) and how much of it the box's own repositories offer
    something newer for (`behind`), both counted in SQL. Three fields are deliberate three-state
    distinctions, because the collapse of each one is the reassuring reading: a null `inventoried_at`
    means **never looked at**, not "0 components, healthy"; a stale `inventory_ok_at` means **reached
    but unreadable**; and `can_roll_back: false` means the host is **refused for upgrades** — a safe
    state, not an error, but one an operator who cannot see it will read as the agent working. Requires
    staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        estate (ListManagedHostsEstate | Unset):
        ordering (ListManagedHostsOrdering | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedHostList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        estate=estate,
        ordering=ordering,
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
    estate: ListManagedHostsEstate | Unset = UNSET,
    ordering: ListManagedHostsOrdering | Unset = UNSET,
) -> Error | ManagedHostList | None:
    """Every box the update agent keeps current, with drift counted (staff).

     The update agent's estate — **not** the Servers tab. `listFleetServers` is worker hosts, the boxes
    that run customer sites; this population is every box we are responsible for keeping current: the
    workers, the six k3s nodes, the CI host and the Lighthouse runner. docs/42 §4 split `hosting.Worker`
    from the platform's own estate because Kubernetes nodes in the Servers table produced 21 dead rows
    and no real box, so a third population gets a third path rather than being folded into either. Each
    row carries what it runs (`components`) and how much of it the box's own repositories offer
    something newer for (`behind`), both counted in SQL. Three fields are deliberate three-state
    distinctions, because the collapse of each one is the reassuring reading: a null `inventoried_at`
    means **never looked at**, not "0 components, healthy"; a stale `inventory_ok_at` means **reached
    but unreadable**; and `can_roll_back: false` means the host is **refused for upgrades** — a safe
    state, not an error, but one an operator who cannot see it will read as the agent working. Requires
    staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        estate (ListManagedHostsEstate | Unset):
        ordering (ListManagedHostsOrdering | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedHostList
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        estate=estate,
        ordering=ordering,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    estate: ListManagedHostsEstate | Unset = UNSET,
    ordering: ListManagedHostsOrdering | Unset = UNSET,
) -> Response[Error | ManagedHostList]:
    """Every box the update agent keeps current, with drift counted (staff).

     The update agent's estate — **not** the Servers tab. `listFleetServers` is worker hosts, the boxes
    that run customer sites; this population is every box we are responsible for keeping current: the
    workers, the six k3s nodes, the CI host and the Lighthouse runner. docs/42 §4 split `hosting.Worker`
    from the platform's own estate because Kubernetes nodes in the Servers table produced 21 dead rows
    and no real box, so a third population gets a third path rather than being folded into either. Each
    row carries what it runs (`components`) and how much of it the box's own repositories offer
    something newer for (`behind`), both counted in SQL. Three fields are deliberate three-state
    distinctions, because the collapse of each one is the reassuring reading: a null `inventoried_at`
    means **never looked at**, not "0 components, healthy"; a stale `inventory_ok_at` means **reached
    but unreadable**; and `can_roll_back: false` means the host is **refused for upgrades** — a safe
    state, not an error, but one an operator who cannot see it will read as the agent working. Requires
    staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        estate (ListManagedHostsEstate | Unset):
        ordering (ListManagedHostsOrdering | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedHostList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        estate=estate,
        ordering=ordering,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    estate: ListManagedHostsEstate | Unset = UNSET,
    ordering: ListManagedHostsOrdering | Unset = UNSET,
) -> Error | ManagedHostList | None:
    """Every box the update agent keeps current, with drift counted (staff).

     The update agent's estate — **not** the Servers tab. `listFleetServers` is worker hosts, the boxes
    that run customer sites; this population is every box we are responsible for keeping current: the
    workers, the six k3s nodes, the CI host and the Lighthouse runner. docs/42 §4 split `hosting.Worker`
    from the platform's own estate because Kubernetes nodes in the Servers table produced 21 dead rows
    and no real box, so a third population gets a third path rather than being folded into either. Each
    row carries what it runs (`components`) and how much of it the box's own repositories offer
    something newer for (`behind`), both counted in SQL. Three fields are deliberate three-state
    distinctions, because the collapse of each one is the reassuring reading: a null `inventoried_at`
    means **never looked at**, not "0 components, healthy"; a stale `inventory_ok_at` means **reached
    but unreadable**; and `can_roll_back: false` means the host is **refused for upgrades** — a safe
    state, not an error, but one an operator who cannot see it will read as the agent working. Requires
    staff + `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        estate (ListManagedHostsEstate | Unset):
        ordering (ListManagedHostsOrdering | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedHostList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            estate=estate,
            ordering=ordering,
        )
    ).parsed
