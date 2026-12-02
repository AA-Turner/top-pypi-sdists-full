from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.patch_status import PatchStatus
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/patch-status",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PatchStatus | None:
    if response.status_code == 200:
        response_200 = PatchStatus.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PatchStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PatchStatus]:
    """The whole estate's patch status — every machine and the platform stack (staff).

     The newest reading of the `patch-status` box job (s1014 L51, docs/1036): for every machine we run —
    worker hosts, cluster nodes, the build box and the CI boxes — what its OWN package manager says is
    pending (and how much of it is security), whether a reboot is due, whether its live patcher
    (KernelCare / KernelCare+) is on the latest patch, and whether its updater (fleet patch wave,
    transactional-update, unattended-upgrades) is actually succeeding; plus each platform component we
    run against upstream's latest stable release, and whether Renovate is moving. Nullable host fields
    mean "could not read", never "nothing to do". `stale` is true when the newest report is older than
    36 h (the job stopped) or none has arrived. `summary` is the same sentence the owner's morning
    summary carries. A pure read: it never touches a host. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PatchStatus]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PatchStatus | None:
    """The whole estate's patch status — every machine and the platform stack (staff).

     The newest reading of the `patch-status` box job (s1014 L51, docs/1036): for every machine we run —
    worker hosts, cluster nodes, the build box and the CI boxes — what its OWN package manager says is
    pending (and how much of it is security), whether a reboot is due, whether its live patcher
    (KernelCare / KernelCare+) is on the latest patch, and whether its updater (fleet patch wave,
    transactional-update, unattended-upgrades) is actually succeeding; plus each platform component we
    run against upstream's latest stable release, and whether Renovate is moving. Nullable host fields
    mean "could not read", never "nothing to do". `stale` is true when the newest report is older than
    36 h (the job stopped) or none has arrived. `summary` is the same sentence the owner's morning
    summary carries. A pure read: it never touches a host. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PatchStatus
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PatchStatus]:
    """The whole estate's patch status — every machine and the platform stack (staff).

     The newest reading of the `patch-status` box job (s1014 L51, docs/1036): for every machine we run —
    worker hosts, cluster nodes, the build box and the CI boxes — what its OWN package manager says is
    pending (and how much of it is security), whether a reboot is due, whether its live patcher
    (KernelCare / KernelCare+) is on the latest patch, and whether its updater (fleet patch wave,
    transactional-update, unattended-upgrades) is actually succeeding; plus each platform component we
    run against upstream's latest stable release, and whether Renovate is moving. Nullable host fields
    mean "could not read", never "nothing to do". `stale` is true when the newest report is older than
    36 h (the job stopped) or none has arrived. `summary` is the same sentence the owner's morning
    summary carries. A pure read: it never touches a host. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PatchStatus]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PatchStatus | None:
    """The whole estate's patch status — every machine and the platform stack (staff).

     The newest reading of the `patch-status` box job (s1014 L51, docs/1036): for every machine we run —
    worker hosts, cluster nodes, the build box and the CI boxes — what its OWN package manager says is
    pending (and how much of it is security), whether a reboot is due, whether its live patcher
    (KernelCare / KernelCare+) is on the latest patch, and whether its updater (fleet patch wave,
    transactional-update, unattended-upgrades) is actually succeeding; plus each platform component we
    run against upstream's latest stable release, and whether Renovate is moving. Nullable host fields
    mean "could not read", never "nothing to do". `stale` is true when the newest report is older than
    36 h (the job stopped) or none has arrived. `summary` is the same sentence the owner's morning
    summary carries. A pure read: it never touches a host. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PatchStatus
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
