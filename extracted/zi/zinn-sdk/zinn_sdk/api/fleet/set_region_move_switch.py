from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.region_move_switch import RegionMoveSwitch
from ...models.set_region_move_switch_body import SetRegionMoveSwitchBody
from ...types import Response


def _get_kwargs(
    *,
    body: SetRegionMoveSwitchBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/region-move/switch",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: SetRegionMoveSwitchBody,
) -> Response[Error | RegionMoveSwitch]:
    """Open or close the customer region move (staff, audited).

     Replaces `enabled` and `proof_org_ids` (omitted = none). Audited with the value before. Requires
    staff + `fleet.manage`.

    Args:
        body (SetRegionMoveSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegionMoveSwitch]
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
    body: SetRegionMoveSwitchBody,
) -> Error | RegionMoveSwitch | None:
    """Open or close the customer region move (staff, audited).

     Replaces `enabled` and `proof_org_ids` (omitted = none). Audited with the value before. Requires
    staff + `fleet.manage`.

    Args:
        body (SetRegionMoveSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegionMoveSwitch
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetRegionMoveSwitchBody,
) -> Response[Error | RegionMoveSwitch]:
    """Open or close the customer region move (staff, audited).

     Replaces `enabled` and `proof_org_ids` (omitted = none). Audited with the value before. Requires
    staff + `fleet.manage`.

    Args:
        body (SetRegionMoveSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegionMoveSwitch]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetRegionMoveSwitchBody,
) -> Error | RegionMoveSwitch | None:
    """Open or close the customer region move (staff, audited).

     Replaces `enabled` and `proof_org_ids` (omitted = none). Audited with the value before. Requires
    staff + `fleet.manage`.

    Args:
        body (SetRegionMoveSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegionMoveSwitch
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
