from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_fleet_scale_out_policies_response_200 import ListFleetScaleOutPoliciesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/scale-out",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListFleetScaleOutPoliciesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListFleetScaleOutPoliciesResponse200.from_dict(response.json())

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
) -> Response[Error | ListFleetScaleOutPoliciesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListFleetScaleOutPoliciesResponse200]:
    """Automatic scale-out limits, per pool (staff).

     The limits on **unattended** fleet spending. The owner ruled on 2026-08-09 that threshold scale-out
    is fully automatic within a hard ceiling - not proposal-and-approve - so these numbers are the only
    thing bounding what the platform will buy on its own: a per-pool floor, a hard ceiling, a cool-down,
    a fuse, and the licence-seat gate (which is not configurable here and still refuses).

    **Every pool the platform can route to is listed, configured or not.** A pool with no policy comes
    back with `configured: false` and the defaults it would receive, because a list that omitted it
    would make "this line is not being scaled" look identical to "this line does not exist".
    `spareCapacity` and `hosts` are read live, not copied from the last sweep. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListFleetScaleOutPoliciesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListFleetScaleOutPoliciesResponse200 | None:
    """Automatic scale-out limits, per pool (staff).

     The limits on **unattended** fleet spending. The owner ruled on 2026-08-09 that threshold scale-out
    is fully automatic within a hard ceiling - not proposal-and-approve - so these numbers are the only
    thing bounding what the platform will buy on its own: a per-pool floor, a hard ceiling, a cool-down,
    a fuse, and the licence-seat gate (which is not configurable here and still refuses).

    **Every pool the platform can route to is listed, configured or not.** A pool with no policy comes
    back with `configured: false` and the defaults it would receive, because a list that omitted it
    would make "this line is not being scaled" look identical to "this line does not exist".
    `spareCapacity` and `hosts` are read live, not copied from the last sweep. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListFleetScaleOutPoliciesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListFleetScaleOutPoliciesResponse200]:
    """Automatic scale-out limits, per pool (staff).

     The limits on **unattended** fleet spending. The owner ruled on 2026-08-09 that threshold scale-out
    is fully automatic within a hard ceiling - not proposal-and-approve - so these numbers are the only
    thing bounding what the platform will buy on its own: a per-pool floor, a hard ceiling, a cool-down,
    a fuse, and the licence-seat gate (which is not configurable here and still refuses).

    **Every pool the platform can route to is listed, configured or not.** A pool with no policy comes
    back with `configured: false` and the defaults it would receive, because a list that omitted it
    would make "this line is not being scaled" look identical to "this line does not exist".
    `spareCapacity` and `hosts` are read live, not copied from the last sweep. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListFleetScaleOutPoliciesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListFleetScaleOutPoliciesResponse200 | None:
    """Automatic scale-out limits, per pool (staff).

     The limits on **unattended** fleet spending. The owner ruled on 2026-08-09 that threshold scale-out
    is fully automatic within a hard ceiling - not proposal-and-approve - so these numbers are the only
    thing bounding what the platform will buy on its own: a per-pool floor, a hard ceiling, a cool-down,
    a fuse, and the licence-seat gate (which is not configurable here and still refuses).

    **Every pool the platform can route to is listed, configured or not.** A pool with no policy comes
    back with `configured: false` and the defaults it would receive, because a list that omitted it
    would make "this line is not being scaled" look identical to "this line does not exist".
    `spareCapacity` and `hosts` are read live, not copied from the last sweep. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListFleetScaleOutPoliciesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
