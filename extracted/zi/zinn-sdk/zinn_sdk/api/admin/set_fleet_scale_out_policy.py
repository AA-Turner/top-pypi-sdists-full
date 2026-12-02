from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_scale_out_policy import FleetScaleOutPolicy
from ...models.fleet_scale_out_policy_update import FleetScaleOutPolicyUpdate
from ...types import Response


def _get_kwargs(
    pool: str,
    *,
    body: FleetScaleOutPolicyUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/fleet/scale-out/{pool}".format(
            pool=quote(str(pool), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetScaleOutPolicy | None:
    if response.status_code == 200:
        response_200 = FleetScaleOutPolicy.from_dict(response.json())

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
) -> Response[Error | FleetScaleOutPolicy]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pool: str,
    *,
    client: AuthenticatedClient | Client,
    body: FleetScaleOutPolicyUpdate,
) -> Response[Error | FleetScaleOutPolicy]:
    """Set one pool's automatic scale-out limits (staff, audit-logged).

     Creates or replaces the policy for one pool. Requires staff + `fleet.manage`, and the audit row
    carries the whole new policy rather than a diff - "who set the ceiling to 12" has to be answerable
    from the log a year later.

    **Arming resets the fuse.** When `enabled` goes false to true the fuse window moves to now, so an
    operator who fixes the cause of repeated rollbacks and re-enables the pool does not watch it disable
    itself again on the next sweep off the old failures. No history is edited to achieve that.

    `maxHosts` has a minimum of 1: zero is not "no scaling", it is a policy that can never act while
    reading armed on every screen - use `enabled` for that.

    Args:
        pool (str):
        body (FleetScaleOutPolicyUpdate): The limits on unattended spending for one pool. Every
            field is a money bound.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetScaleOutPolicy]
    """

    kwargs = _get_kwargs(
        pool=pool,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pool: str,
    *,
    client: AuthenticatedClient | Client,
    body: FleetScaleOutPolicyUpdate,
) -> Error | FleetScaleOutPolicy | None:
    """Set one pool's automatic scale-out limits (staff, audit-logged).

     Creates or replaces the policy for one pool. Requires staff + `fleet.manage`, and the audit row
    carries the whole new policy rather than a diff - "who set the ceiling to 12" has to be answerable
    from the log a year later.

    **Arming resets the fuse.** When `enabled` goes false to true the fuse window moves to now, so an
    operator who fixes the cause of repeated rollbacks and re-enables the pool does not watch it disable
    itself again on the next sweep off the old failures. No history is edited to achieve that.

    `maxHosts` has a minimum of 1: zero is not "no scaling", it is a policy that can never act while
    reading armed on every screen - use `enabled` for that.

    Args:
        pool (str):
        body (FleetScaleOutPolicyUpdate): The limits on unattended spending for one pool. Every
            field is a money bound.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetScaleOutPolicy
    """

    return sync_detailed(
        pool=pool,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    pool: str,
    *,
    client: AuthenticatedClient | Client,
    body: FleetScaleOutPolicyUpdate,
) -> Response[Error | FleetScaleOutPolicy]:
    """Set one pool's automatic scale-out limits (staff, audit-logged).

     Creates or replaces the policy for one pool. Requires staff + `fleet.manage`, and the audit row
    carries the whole new policy rather than a diff - "who set the ceiling to 12" has to be answerable
    from the log a year later.

    **Arming resets the fuse.** When `enabled` goes false to true the fuse window moves to now, so an
    operator who fixes the cause of repeated rollbacks and re-enables the pool does not watch it disable
    itself again on the next sweep off the old failures. No history is edited to achieve that.

    `maxHosts` has a minimum of 1: zero is not "no scaling", it is a policy that can never act while
    reading armed on every screen - use `enabled` for that.

    Args:
        pool (str):
        body (FleetScaleOutPolicyUpdate): The limits on unattended spending for one pool. Every
            field is a money bound.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetScaleOutPolicy]
    """

    kwargs = _get_kwargs(
        pool=pool,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pool: str,
    *,
    client: AuthenticatedClient | Client,
    body: FleetScaleOutPolicyUpdate,
) -> Error | FleetScaleOutPolicy | None:
    """Set one pool's automatic scale-out limits (staff, audit-logged).

     Creates or replaces the policy for one pool. Requires staff + `fleet.manage`, and the audit row
    carries the whole new policy rather than a diff - "who set the ceiling to 12" has to be answerable
    from the log a year later.

    **Arming resets the fuse.** When `enabled` goes false to true the fuse window moves to now, so an
    operator who fixes the cause of repeated rollbacks and re-enables the pool does not watch it disable
    itself again on the next sweep off the old failures. No history is edited to achieve that.

    `maxHosts` has a minimum of 1: zero is not "no scaling", it is a policy that can never act while
    reading armed on every screen - use `enabled` for that.

    Args:
        pool (str):
        body (FleetScaleOutPolicyUpdate): The limits on unattended spending for one pool. Every
            field is a money bound.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetScaleOutPolicy
    """

    return (
        await asyncio_detailed(
            pool=pool,
            client=client,
            body=body,
        )
    ).parsed
