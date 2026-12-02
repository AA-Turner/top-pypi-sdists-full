from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_staff_ip_allow_entries_response_200 import ListStaffIpAllowEntriesResponse200
from ...models.list_staff_ip_allow_entries_scope import ListStaffIpAllowEntriesScope
from ...types import Response


def _get_kwargs(
    scope: ListStaffIpAllowEntriesScope,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ip-allow/{scope}".format(
            scope=quote(str(scope), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ListStaffIpAllowEntriesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListStaffIpAllowEntriesResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ListStaffIpAllowEntriesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    scope: ListStaffIpAllowEntriesScope,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ListStaffIpAllowEntriesResponse200]:
    """A staff IP allow-list.

     Staff-only (#1493, lists 1 and 2). The two scopes are governed by DIFFERENT permission keys on
    purpose: narrowing `staff_site` badly costs support access to customer sites, while narrowing
    `staff_infra` badly costs access to the platform itself - from the machine you would use to undo it.

    Args:
        scope (ListStaffIpAllowEntriesScope):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListStaffIpAllowEntriesResponse200]
    """

    kwargs = _get_kwargs(
        scope=scope,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    scope: ListStaffIpAllowEntriesScope,
    *,
    client: AuthenticatedClient | Client,
) -> ListStaffIpAllowEntriesResponse200 | None:
    """A staff IP allow-list.

     Staff-only (#1493, lists 1 and 2). The two scopes are governed by DIFFERENT permission keys on
    purpose: narrowing `staff_site` badly costs support access to customer sites, while narrowing
    `staff_infra` badly costs access to the platform itself - from the machine you would use to undo it.

    Args:
        scope (ListStaffIpAllowEntriesScope):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListStaffIpAllowEntriesResponse200
    """

    return sync_detailed(
        scope=scope,
        client=client,
    ).parsed


async def asyncio_detailed(
    scope: ListStaffIpAllowEntriesScope,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ListStaffIpAllowEntriesResponse200]:
    """A staff IP allow-list.

     Staff-only (#1493, lists 1 and 2). The two scopes are governed by DIFFERENT permission keys on
    purpose: narrowing `staff_site` badly costs support access to customer sites, while narrowing
    `staff_infra` badly costs access to the platform itself - from the machine you would use to undo it.

    Args:
        scope (ListStaffIpAllowEntriesScope):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListStaffIpAllowEntriesResponse200]
    """

    kwargs = _get_kwargs(
        scope=scope,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    scope: ListStaffIpAllowEntriesScope,
    *,
    client: AuthenticatedClient | Client,
) -> ListStaffIpAllowEntriesResponse200 | None:
    """A staff IP allow-list.

     Staff-only (#1493, lists 1 and 2). The two scopes are governed by DIFFERENT permission keys on
    purpose: narrowing `staff_site` badly costs support access to customer sites, while narrowing
    `staff_infra` badly costs access to the platform itself - from the machine you would use to undo it.

    Args:
        scope (ListStaffIpAllowEntriesScope):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListStaffIpAllowEntriesResponse200
    """

    return (
        await asyncio_detailed(
            scope=scope,
            client=client,
        )
    ).parsed
