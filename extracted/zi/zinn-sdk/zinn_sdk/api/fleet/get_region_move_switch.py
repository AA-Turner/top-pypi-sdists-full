from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.region_move_switch import RegionMoveSwitch
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/region-move/switch",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RegionMoveSwitch | None:
    if response.status_code == 200:
        response_200 = RegionMoveSwitch.from_dict(response.json())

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
) -> Response[Error | RegionMoveSwitch]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegionMoveSwitch]:
    """Whether customers may move their own sites between regions (staff).

     Ships closed: region moves are sold only once moves are proven reliable. While `enabled` is false,
    only the orgs in `proof_org_ids` are offered the move. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegionMoveSwitch]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | RegionMoveSwitch | None:
    """Whether customers may move their own sites between regions (staff).

     Ships closed: region moves are sold only once moves are proven reliable. While `enabled` is false,
    only the orgs in `proof_org_ids` are offered the move. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegionMoveSwitch
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegionMoveSwitch]:
    """Whether customers may move their own sites between regions (staff).

     Ships closed: region moves are sold only once moves are proven reliable. While `enabled` is false,
    only the orgs in `proof_org_ids` are offered the move. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegionMoveSwitch]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | RegionMoveSwitch | None:
    """Whether customers may move their own sites between regions (staff).

     Ships closed: region moves are sold only once moves are proven reliable. While `enabled` is false,
    only the orgs in `proof_org_ids` are offered the move. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegionMoveSwitch
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
