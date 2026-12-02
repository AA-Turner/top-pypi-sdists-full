from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ip_allow_entry import IpAllowEntry
from ...models.ip_allow_entry_write import IpAllowEntryWrite
from ...models.update_staff_ip_allow_entry_scope import UpdateStaffIpAllowEntryScope
from ...types import Response


def _get_kwargs(
    scope: UpdateStaffIpAllowEntryScope,
    entry_id: UUID,
    *,
    body: IpAllowEntryWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/ip-allow/{scope}/{entry_id}".format(
            scope=quote(str(scope), safe=""),
            entry_id=quote(str(entry_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> IpAllowEntry | None:
    if response.status_code == 200:
        response_200 = IpAllowEntry.from_dict(response.json())

        return response_200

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
    scope: UpdateStaffIpAllowEntryScope,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
) -> Response[IpAllowEntry]:
    """Change a staff allow-list entry.

     Partial update, including the `enabled` toggle that narrows access without losing the record of what
    was turned off.

    Args:
        scope (UpdateStaffIpAllowEntryScope):
        entry_id (UUID):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IpAllowEntry]
    """

    kwargs = _get_kwargs(
        scope=scope,
        entry_id=entry_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    scope: UpdateStaffIpAllowEntryScope,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
) -> IpAllowEntry | None:
    """Change a staff allow-list entry.

     Partial update, including the `enabled` toggle that narrows access without losing the record of what
    was turned off.

    Args:
        scope (UpdateStaffIpAllowEntryScope):
        entry_id (UUID):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        IpAllowEntry
    """

    return sync_detailed(
        scope=scope,
        entry_id=entry_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    scope: UpdateStaffIpAllowEntryScope,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
) -> Response[IpAllowEntry]:
    """Change a staff allow-list entry.

     Partial update, including the `enabled` toggle that narrows access without losing the record of what
    was turned off.

    Args:
        scope (UpdateStaffIpAllowEntryScope):
        entry_id (UUID):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IpAllowEntry]
    """

    kwargs = _get_kwargs(
        scope=scope,
        entry_id=entry_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    scope: UpdateStaffIpAllowEntryScope,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
) -> IpAllowEntry | None:
    """Change a staff allow-list entry.

     Partial update, including the `enabled` toggle that narrows access without losing the record of what
    was turned off.

    Args:
        scope (UpdateStaffIpAllowEntryScope):
        entry_id (UUID):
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
            entry_id=entry_id,
            client=client,
            body=body,
        )
    ).parsed
