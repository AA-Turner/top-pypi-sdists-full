from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_staff_ip_allow_entry_scope import CreateStaffIpAllowEntryScope
from ...models.ip_allow_entry import IpAllowEntry
from ...models.ip_allow_entry_write import IpAllowEntryWrite
from ...types import Response


def _get_kwargs(
    scope: CreateStaffIpAllowEntryScope,
    *,
    body: IpAllowEntryWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ip-allow/{scope}".format(
            scope=quote(str(scope), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> IpAllowEntry | None:
    if response.status_code == 201:
        response_201 = IpAllowEntry.from_dict(response.json())

        return response_201

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[IpAllowEntry]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    scope: CreateStaffIpAllowEntryScope,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
) -> Response[IpAllowEntry]:
    """Add a staff allow-list entry.

     Adds one range to a staff list. Give it an expiry if it is temporary - a range added from a hotel
    should not still be here in a year.

    Args:
        scope (CreateStaffIpAllowEntryScope):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IpAllowEntry]
    """

    kwargs = _get_kwargs(
        scope=scope,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    scope: CreateStaffIpAllowEntryScope,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
) -> IpAllowEntry | None:
    """Add a staff allow-list entry.

     Adds one range to a staff list. Give it an expiry if it is temporary - a range added from a hotel
    should not still be here in a year.

    Args:
        scope (CreateStaffIpAllowEntryScope):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        IpAllowEntry
    """

    return sync_detailed(
        scope=scope,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    scope: CreateStaffIpAllowEntryScope,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
) -> Response[IpAllowEntry]:
    """Add a staff allow-list entry.

     Adds one range to a staff list. Give it an expiry if it is temporary - a range added from a hotel
    should not still be here in a year.

    Args:
        scope (CreateStaffIpAllowEntryScope):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IpAllowEntry]
    """

    kwargs = _get_kwargs(
        scope=scope,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    scope: CreateStaffIpAllowEntryScope,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
) -> IpAllowEntry | None:
    """Add a staff allow-list entry.

     Adds one range to a staff list. Give it an expiry if it is temporary - a range added from a hotel
    should not still be here in a year.

    Args:
        scope (CreateStaffIpAllowEntryScope):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        IpAllowEntry
    """

    return (
        await asyncio_detailed(
            scope=scope,
            client=client,
            body=body,
        )
    ).parsed
