from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_private_network_gateways_response_200 import ListPrivateNetworkGatewaysResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/private-network/gateways",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ListPrivateNetworkGatewaysResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPrivateNetworkGatewaysResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = cast(Any, None)
        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ListPrivateNetworkGatewaysResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Any | ListPrivateNetworkGatewaysResponse200]:
    """Every private-network gateway, its load and its sync state (staff).

     The staff view of the Zinn® Private Network fleet (`docs/262`). Requires staff + `fleet.view`.

    **Read-only by design.** Gateways are created by Terraform (§2.11) and adopted by `manage.py
    adopt_private_network_gateway`, which reads the box's public key off the machine itself. There is
    deliberately nothing to POST here: a console button that created infrastructure would be exactly the
    snowflake that rule exists to prevent.

    **Why this endpoint exists.** A gateway serves every customer in its region, so gateways do not
    auto-scale on customer count — the trigger for a second box is throughput. That is only a defensible
    design if somebody can see when one is needed, and `summary.active_devices` against
    `summary.gateways` is the number that answers it.

    **`health` is derived from two timestamps, not one.** `last_sync_attempted_at` moves for every
    gateway the sweep REACHES, before the result is read; `last_synced_at` moves only when the push
    landed. `never_reached` (usually a missing credential or a box built and not adopted) is a different
    job from `failing` (a live fault on a machine carrying customer traffic), and collapsing them would
    throw away which one to go and do. A customer's revocation is real only once `last_synced_at` moves.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ListPrivateNetworkGatewaysResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Any | ListPrivateNetworkGatewaysResponse200 | None:
    """Every private-network gateway, its load and its sync state (staff).

     The staff view of the Zinn® Private Network fleet (`docs/262`). Requires staff + `fleet.view`.

    **Read-only by design.** Gateways are created by Terraform (§2.11) and adopted by `manage.py
    adopt_private_network_gateway`, which reads the box's public key off the machine itself. There is
    deliberately nothing to POST here: a console button that created infrastructure would be exactly the
    snowflake that rule exists to prevent.

    **Why this endpoint exists.** A gateway serves every customer in its region, so gateways do not
    auto-scale on customer count — the trigger for a second box is throughput. That is only a defensible
    design if somebody can see when one is needed, and `summary.active_devices` against
    `summary.gateways` is the number that answers it.

    **`health` is derived from two timestamps, not one.** `last_sync_attempted_at` moves for every
    gateway the sweep REACHES, before the result is read; `last_synced_at` moves only when the push
    landed. `never_reached` (usually a missing credential or a box built and not adopted) is a different
    job from `failing` (a live fault on a machine carrying customer traffic), and collapsing them would
    throw away which one to go and do. A customer's revocation is real only once `last_synced_at` moves.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ListPrivateNetworkGatewaysResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Any | ListPrivateNetworkGatewaysResponse200]:
    """Every private-network gateway, its load and its sync state (staff).

     The staff view of the Zinn® Private Network fleet (`docs/262`). Requires staff + `fleet.view`.

    **Read-only by design.** Gateways are created by Terraform (§2.11) and adopted by `manage.py
    adopt_private_network_gateway`, which reads the box's public key off the machine itself. There is
    deliberately nothing to POST here: a console button that created infrastructure would be exactly the
    snowflake that rule exists to prevent.

    **Why this endpoint exists.** A gateway serves every customer in its region, so gateways do not
    auto-scale on customer count — the trigger for a second box is throughput. That is only a defensible
    design if somebody can see when one is needed, and `summary.active_devices` against
    `summary.gateways` is the number that answers it.

    **`health` is derived from two timestamps, not one.** `last_sync_attempted_at` moves for every
    gateway the sweep REACHES, before the result is read; `last_synced_at` moves only when the push
    landed. `never_reached` (usually a missing credential or a box built and not adopted) is a different
    job from `failing` (a live fault on a machine carrying customer traffic), and collapsing them would
    throw away which one to go and do. A customer's revocation is real only once `last_synced_at` moves.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ListPrivateNetworkGatewaysResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Any | ListPrivateNetworkGatewaysResponse200 | None:
    """Every private-network gateway, its load and its sync state (staff).

     The staff view of the Zinn® Private Network fleet (`docs/262`). Requires staff + `fleet.view`.

    **Read-only by design.** Gateways are created by Terraform (§2.11) and adopted by `manage.py
    adopt_private_network_gateway`, which reads the box's public key off the machine itself. There is
    deliberately nothing to POST here: a console button that created infrastructure would be exactly the
    snowflake that rule exists to prevent.

    **Why this endpoint exists.** A gateway serves every customer in its region, so gateways do not
    auto-scale on customer count — the trigger for a second box is throughput. That is only a defensible
    design if somebody can see when one is needed, and `summary.active_devices` against
    `summary.gateways` is the number that answers it.

    **`health` is derived from two timestamps, not one.** `last_sync_attempted_at` moves for every
    gateway the sweep REACHES, before the result is read; `last_synced_at` moves only when the push
    landed. `never_reached` (usually a missing credential or a box built and not adopted) is a different
    job from `failing` (a live fault on a machine carrying customer traffic), and collapsing them would
    throw away which one to go and do. A customer's revocation is real only once `last_synced_at` moves.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ListPrivateNetworkGatewaysResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
