from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_host_software_list import ManagedHostSoftwareList
from ...types import Response


def _get_kwargs(
    host_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/hosts/{host_id}/software".format(
            host_id=quote(str(host_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedHostSoftwareList | None:
    if response.status_code == 200:
        response_200 = ManagedHostSoftwareList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ManagedHostSoftwareList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    host_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ManagedHostSoftwareList]:
    """What one box is actually running, and what its repos offer (staff).

     Every component inventoried on this host: the installed version read from the package manager, what
    the box's own repositories offer, and the two timestamps that answer different questions —
    `checked_at` is when the row was last CONFIRMED, `changed_at` is when the installed version last
    actually moved. A component that has not moved in a year is not stale; a row nobody has re-read for
    a week is, and one column cannot say both. An empty `available_version` means **unknown**, never "up
    to date": the box's repositories may simply not have been readable on the last pass. Not paginated —
    a CloudLinux worker reports on the order of forty components and the ingest refuses a document over
    500, so the response is bounded by a validator that already exists. Requires staff + `fleet.view`.

    Args:
        host_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedHostSoftwareList]
    """

    kwargs = _get_kwargs(
        host_id=host_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    host_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ManagedHostSoftwareList | None:
    """What one box is actually running, and what its repos offer (staff).

     Every component inventoried on this host: the installed version read from the package manager, what
    the box's own repositories offer, and the two timestamps that answer different questions —
    `checked_at` is when the row was last CONFIRMED, `changed_at` is when the installed version last
    actually moved. A component that has not moved in a year is not stale; a row nobody has re-read for
    a week is, and one column cannot say both. An empty `available_version` means **unknown**, never "up
    to date": the box's repositories may simply not have been readable on the last pass. Not paginated —
    a CloudLinux worker reports on the order of forty components and the ingest refuses a document over
    500, so the response is bounded by a validator that already exists. Requires staff + `fleet.view`.

    Args:
        host_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedHostSoftwareList
    """

    return sync_detailed(
        host_id=host_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    host_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ManagedHostSoftwareList]:
    """What one box is actually running, and what its repos offer (staff).

     Every component inventoried on this host: the installed version read from the package manager, what
    the box's own repositories offer, and the two timestamps that answer different questions —
    `checked_at` is when the row was last CONFIRMED, `changed_at` is when the installed version last
    actually moved. A component that has not moved in a year is not stale; a row nobody has re-read for
    a week is, and one column cannot say both. An empty `available_version` means **unknown**, never "up
    to date": the box's repositories may simply not have been readable on the last pass. Not paginated —
    a CloudLinux worker reports on the order of forty components and the ingest refuses a document over
    500, so the response is bounded by a validator that already exists. Requires staff + `fleet.view`.

    Args:
        host_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedHostSoftwareList]
    """

    kwargs = _get_kwargs(
        host_id=host_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    host_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ManagedHostSoftwareList | None:
    """What one box is actually running, and what its repos offer (staff).

     Every component inventoried on this host: the installed version read from the package manager, what
    the box's own repositories offer, and the two timestamps that answer different questions —
    `checked_at` is when the row was last CONFIRMED, `changed_at` is when the installed version last
    actually moved. A component that has not moved in a year is not stale; a row nobody has re-read for
    a week is, and one column cannot say both. An empty `available_version` means **unknown**, never "up
    to date": the box's repositories may simply not have been readable on the last pass. Not paginated —
    a CloudLinux worker reports on the order of forty components and the ingest refuses a document over
    500, so the response is bounded by a validator that already exists. Requires staff + `fleet.view`.

    Args:
        host_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedHostSoftwareList
    """

    return (
        await asyncio_detailed(
            host_id=host_id,
            client=client,
        )
    ).parsed
