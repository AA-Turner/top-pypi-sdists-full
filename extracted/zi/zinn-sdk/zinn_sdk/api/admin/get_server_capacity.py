from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_server_capacity_response_200 import GetServerCapacityResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform/servers",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetServerCapacityResponse200 | None:
    if response.status_code == 200:
        response_200 = GetServerCapacityResponse200.from_dict(response.json())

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
) -> Response[Error | GetServerCapacityResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetServerCapacityResponse200]:
    """Capacity and health of every server - disk, inodes, RAM, CPU, load, sites, days-to-full (staff).

     Every server we run, in display groups (`groups`, in order): hosting, magento, mail, cluster (each
    Kubernetes node, with its `sub_roles` and pods / CPU / memory requests as `units`), ci, network
    (owned egress, private-network gateway), launch, customer_compute and v1. Rows are the UNION of what
    pushes metrics, the engine's `Worker` table and the supplier inventory (Hetzner Cloud + Robot), so a
    billed server that pushes nothing is still a row (`source: none`, status `critical` with
    `not_reporting`), never an absence. Customer compute, launch-project and V1 servers carry no V2
    agent by design (`agent_expected: false`, status `unmonitored`, no problems): they are listed with
    their `size`; launch and V1 are monitored by their own projects, and V1 capacity is read on V1's own
    page (`v1_capacity_url`). The dev workstation is not production and is not listed. Within each
    group, worst first: the fullest real filesystem, inode use, RAM, CPU busy (15 min), load per core,
    sites placed against the box's capacity, the measured days until the fullest filesystem fills (least
    squares over 3 days, `null` when there is not enough history), seconds since the box last reported,
    and a status (`critical`, `warning`, `watch`, `ok`) computed from the SAME lines the `zinn-server-
    capacity` PrometheusRule pages on (75 / 85 / 95 % disk, 14 / 3 days to full). Requires staff +
    `platform.observability.read`.

    **`available: false` is not "nothing is filling up".** Every box pushes a root filesystem and a load
    average, so zero series is a monitoring failure. Hosting boxes the engine knows about that push
    nothing are listed in `silent_workers`, never dropped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetServerCapacityResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetServerCapacityResponse200 | None:
    """Capacity and health of every server - disk, inodes, RAM, CPU, load, sites, days-to-full (staff).

     Every server we run, in display groups (`groups`, in order): hosting, magento, mail, cluster (each
    Kubernetes node, with its `sub_roles` and pods / CPU / memory requests as `units`), ci, network
    (owned egress, private-network gateway), launch, customer_compute and v1. Rows are the UNION of what
    pushes metrics, the engine's `Worker` table and the supplier inventory (Hetzner Cloud + Robot), so a
    billed server that pushes nothing is still a row (`source: none`, status `critical` with
    `not_reporting`), never an absence. Customer compute, launch-project and V1 servers carry no V2
    agent by design (`agent_expected: false`, status `unmonitored`, no problems): they are listed with
    their `size`; launch and V1 are monitored by their own projects, and V1 capacity is read on V1's own
    page (`v1_capacity_url`). The dev workstation is not production and is not listed. Within each
    group, worst first: the fullest real filesystem, inode use, RAM, CPU busy (15 min), load per core,
    sites placed against the box's capacity, the measured days until the fullest filesystem fills (least
    squares over 3 days, `null` when there is not enough history), seconds since the box last reported,
    and a status (`critical`, `warning`, `watch`, `ok`) computed from the SAME lines the `zinn-server-
    capacity` PrometheusRule pages on (75 / 85 / 95 % disk, 14 / 3 days to full). Requires staff +
    `platform.observability.read`.

    **`available: false` is not "nothing is filling up".** Every box pushes a root filesystem and a load
    average, so zero series is a monitoring failure. Hosting boxes the engine knows about that push
    nothing are listed in `silent_workers`, never dropped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetServerCapacityResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetServerCapacityResponse200]:
    """Capacity and health of every server - disk, inodes, RAM, CPU, load, sites, days-to-full (staff).

     Every server we run, in display groups (`groups`, in order): hosting, magento, mail, cluster (each
    Kubernetes node, with its `sub_roles` and pods / CPU / memory requests as `units`), ci, network
    (owned egress, private-network gateway), launch, customer_compute and v1. Rows are the UNION of what
    pushes metrics, the engine's `Worker` table and the supplier inventory (Hetzner Cloud + Robot), so a
    billed server that pushes nothing is still a row (`source: none`, status `critical` with
    `not_reporting`), never an absence. Customer compute, launch-project and V1 servers carry no V2
    agent by design (`agent_expected: false`, status `unmonitored`, no problems): they are listed with
    their `size`; launch and V1 are monitored by their own projects, and V1 capacity is read on V1's own
    page (`v1_capacity_url`). The dev workstation is not production and is not listed. Within each
    group, worst first: the fullest real filesystem, inode use, RAM, CPU busy (15 min), load per core,
    sites placed against the box's capacity, the measured days until the fullest filesystem fills (least
    squares over 3 days, `null` when there is not enough history), seconds since the box last reported,
    and a status (`critical`, `warning`, `watch`, `ok`) computed from the SAME lines the `zinn-server-
    capacity` PrometheusRule pages on (75 / 85 / 95 % disk, 14 / 3 days to full). Requires staff +
    `platform.observability.read`.

    **`available: false` is not "nothing is filling up".** Every box pushes a root filesystem and a load
    average, so zero series is a monitoring failure. Hosting boxes the engine knows about that push
    nothing are listed in `silent_workers`, never dropped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetServerCapacityResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetServerCapacityResponse200 | None:
    """Capacity and health of every server - disk, inodes, RAM, CPU, load, sites, days-to-full (staff).

     Every server we run, in display groups (`groups`, in order): hosting, magento, mail, cluster (each
    Kubernetes node, with its `sub_roles` and pods / CPU / memory requests as `units`), ci, network
    (owned egress, private-network gateway), launch, customer_compute and v1. Rows are the UNION of what
    pushes metrics, the engine's `Worker` table and the supplier inventory (Hetzner Cloud + Robot), so a
    billed server that pushes nothing is still a row (`source: none`, status `critical` with
    `not_reporting`), never an absence. Customer compute, launch-project and V1 servers carry no V2
    agent by design (`agent_expected: false`, status `unmonitored`, no problems): they are listed with
    their `size`; launch and V1 are monitored by their own projects, and V1 capacity is read on V1's own
    page (`v1_capacity_url`). The dev workstation is not production and is not listed. Within each
    group, worst first: the fullest real filesystem, inode use, RAM, CPU busy (15 min), load per core,
    sites placed against the box's capacity, the measured days until the fullest filesystem fills (least
    squares over 3 days, `null` when there is not enough history), seconds since the box last reported,
    and a status (`critical`, `warning`, `watch`, `ok`) computed from the SAME lines the `zinn-server-
    capacity` PrometheusRule pages on (75 / 85 / 95 % disk, 14 / 3 days to full). Requires staff +
    `platform.observability.read`.

    **`available: false` is not "nothing is filling up".** Every box pushes a root filesystem and a load
    average, so zero series is a monitoring failure. Hosting boxes the engine knows about that push
    nothing are listed in `silent_workers`, never dropped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetServerCapacityResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
