from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.infrastructure_address_list import InfrastructureAddressList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    refresh: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["refresh"] = refresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/infrastructure/ips",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | InfrastructureAddressList | None:
    if response.status_code == 200:
        response_200 = InfrastructureAddressList.from_dict(response.json())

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
) -> Response[Error | InfrastructureAddressList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Response[Error | InfrastructureAddressList]:
    """Every IP address we own, live from the cloud provider (staff).

     Third parties (hosting suppliers, registrars, payment providers, mail relays) require IP allow-
    lists, and there was nowhere in admin to see our own addresses.

    Read **live from the provider** and cached for a minute — never a stored list. A hardcoded inventory
    is correct on the day it is written and silently wrong the first time a box is replaced, at which
    point the allow-list it fed is wrong too, and fails closed at a vendor.

    WARNING: there is **no NAT gateway**. Pods egress via whichever node they are scheduled on, and pods
    move. Allow-list every address flagged `egress`, not only the node a service happens to be running
    on. Requires staff + `platform.observability.read`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InfrastructureAddressList]
    """

    kwargs = _get_kwargs(
        refresh=refresh,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Error | InfrastructureAddressList | None:
    """Every IP address we own, live from the cloud provider (staff).

     Third parties (hosting suppliers, registrars, payment providers, mail relays) require IP allow-
    lists, and there was nowhere in admin to see our own addresses.

    Read **live from the provider** and cached for a minute — never a stored list. A hardcoded inventory
    is correct on the day it is written and silently wrong the first time a box is replaced, at which
    point the allow-list it fed is wrong too, and fails closed at a vendor.

    WARNING: there is **no NAT gateway**. Pods egress via whichever node they are scheduled on, and pods
    move. Allow-list every address flagged `egress`, not only the node a service happens to be running
    on. Requires staff + `platform.observability.read`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InfrastructureAddressList
    """

    return sync_detailed(
        client=client,
        refresh=refresh,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Response[Error | InfrastructureAddressList]:
    """Every IP address we own, live from the cloud provider (staff).

     Third parties (hosting suppliers, registrars, payment providers, mail relays) require IP allow-
    lists, and there was nowhere in admin to see our own addresses.

    Read **live from the provider** and cached for a minute — never a stored list. A hardcoded inventory
    is correct on the day it is written and silently wrong the first time a box is replaced, at which
    point the allow-list it fed is wrong too, and fails closed at a vendor.

    WARNING: there is **no NAT gateway**. Pods egress via whichever node they are scheduled on, and pods
    move. Allow-list every address flagged `egress`, not only the node a service happens to be running
    on. Requires staff + `platform.observability.read`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InfrastructureAddressList]
    """

    kwargs = _get_kwargs(
        refresh=refresh,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Error | InfrastructureAddressList | None:
    """Every IP address we own, live from the cloud provider (staff).

     Third parties (hosting suppliers, registrars, payment providers, mail relays) require IP allow-
    lists, and there was nowhere in admin to see our own addresses.

    Read **live from the provider** and cached for a minute — never a stored list. A hardcoded inventory
    is correct on the day it is written and silently wrong the first time a box is replaced, at which
    point the allow-list it fed is wrong too, and fails closed at a vendor.

    WARNING: there is **no NAT gateway**. Pods egress via whichever node they are scheduled on, and pods
    move. Allow-list every address flagged `egress`, not only the node a service happens to be running
    on. Requires staff + `platform.observability.read`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InfrastructureAddressList
    """

    return (
        await asyncio_detailed(
            client=client,
            refresh=refresh,
        )
    ).parsed
