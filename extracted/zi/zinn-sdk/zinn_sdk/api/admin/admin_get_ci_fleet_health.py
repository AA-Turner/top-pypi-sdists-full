from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ci_fleet_health_envelope import CiFleetHealthEnvelope
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    include_retired: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["include_retired"] = include_retired

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ci-fleet/health",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CiFleetHealthEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = CiFleetHealthEnvelope.from_dict(response.json())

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
) -> Response[CiFleetHealthEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_retired: bool | Unset = False,
) -> Response[CiFleetHealthEnvelope | Error]:
    """The CI runner boxes — disk, INODES and janitor liveness (staff).

     On 2026-08-31 `zinn-ci-h7` failed every job that landed on it for over an hour at **5% disk and 100%
    inodes** — `No space left on device` with 167 GB free — and there was nowhere in admin to see it.
    The runner-level alerts were green throughout, correctly: the runners really were online and busy,
    and the box underneath them was full.

    `inode_pct` is therefore a first-class field beside `disk_pct`, not a detail. Every capacity check
    this estate owned read bytes, and bytes were fine.

    The population is the **expected** fleet, taken from GitHub's runner roster — not the set of boxes
    that have reported. A box that has stopped answering appears with `state: unknown` and null
    readings; it is never omitted and never rendered as `0%`, because a box too broken to report is
    exactly the one worth seeing. When `roster_ok` is `false` the roster itself could not be read and
    the list is only the boxes that reported, which is a narrower population — treat the absence of a
    box as unproven rather than as good news. Requires staff + `platform.observability.read`.

    Args:
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CiFleetHealthEnvelope | Error]
    """

    kwargs = _get_kwargs(
        include_retired=include_retired,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    include_retired: bool | Unset = False,
) -> CiFleetHealthEnvelope | Error | None:
    """The CI runner boxes — disk, INODES and janitor liveness (staff).

     On 2026-08-31 `zinn-ci-h7` failed every job that landed on it for over an hour at **5% disk and 100%
    inodes** — `No space left on device` with 167 GB free — and there was nowhere in admin to see it.
    The runner-level alerts were green throughout, correctly: the runners really were online and busy,
    and the box underneath them was full.

    `inode_pct` is therefore a first-class field beside `disk_pct`, not a detail. Every capacity check
    this estate owned read bytes, and bytes were fine.

    The population is the **expected** fleet, taken from GitHub's runner roster — not the set of boxes
    that have reported. A box that has stopped answering appears with `state: unknown` and null
    readings; it is never omitted and never rendered as `0%`, because a box too broken to report is
    exactly the one worth seeing. When `roster_ok` is `false` the roster itself could not be read and
    the list is only the boxes that reported, which is a narrower population — treat the absence of a
    box as unproven rather than as good news. Requires staff + `platform.observability.read`.

    Args:
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CiFleetHealthEnvelope | Error
    """

    return sync_detailed(
        client=client,
        include_retired=include_retired,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_retired: bool | Unset = False,
) -> Response[CiFleetHealthEnvelope | Error]:
    """The CI runner boxes — disk, INODES and janitor liveness (staff).

     On 2026-08-31 `zinn-ci-h7` failed every job that landed on it for over an hour at **5% disk and 100%
    inodes** — `No space left on device` with 167 GB free — and there was nowhere in admin to see it.
    The runner-level alerts were green throughout, correctly: the runners really were online and busy,
    and the box underneath them was full.

    `inode_pct` is therefore a first-class field beside `disk_pct`, not a detail. Every capacity check
    this estate owned read bytes, and bytes were fine.

    The population is the **expected** fleet, taken from GitHub's runner roster — not the set of boxes
    that have reported. A box that has stopped answering appears with `state: unknown` and null
    readings; it is never omitted and never rendered as `0%`, because a box too broken to report is
    exactly the one worth seeing. When `roster_ok` is `false` the roster itself could not be read and
    the list is only the boxes that reported, which is a narrower population — treat the absence of a
    box as unproven rather than as good news. Requires staff + `platform.observability.read`.

    Args:
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CiFleetHealthEnvelope | Error]
    """

    kwargs = _get_kwargs(
        include_retired=include_retired,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    include_retired: bool | Unset = False,
) -> CiFleetHealthEnvelope | Error | None:
    """The CI runner boxes — disk, INODES and janitor liveness (staff).

     On 2026-08-31 `zinn-ci-h7` failed every job that landed on it for over an hour at **5% disk and 100%
    inodes** — `No space left on device` with 167 GB free — and there was nowhere in admin to see it.
    The runner-level alerts were green throughout, correctly: the runners really were online and busy,
    and the box underneath them was full.

    `inode_pct` is therefore a first-class field beside `disk_pct`, not a detail. Every capacity check
    this estate owned read bytes, and bytes were fine.

    The population is the **expected** fleet, taken from GitHub's runner roster — not the set of boxes
    that have reported. A box that has stopped answering appears with `state: unknown` and null
    readings; it is never omitted and never rendered as `0%`, because a box too broken to report is
    exactly the one worth seeing. When `roster_ok` is `false` the roster itself could not be read and
    the list is only the boxes that reported, which is a narrower population — treat the absence of a
    box as unproven rather than as good news. Requires staff + `platform.observability.read`.

    Args:
        include_retired (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CiFleetHealthEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            include_retired=include_retired,
        )
    ).parsed
