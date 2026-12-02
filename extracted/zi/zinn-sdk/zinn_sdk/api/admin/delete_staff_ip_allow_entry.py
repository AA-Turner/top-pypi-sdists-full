from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_staff_ip_allow_entry_scope import DeleteStaffIpAllowEntryScope
from ...types import Response


def _get_kwargs(
    scope: DeleteStaffIpAllowEntryScope,
    entry_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/ip-allow/{scope}/{entry_id}".format(
            scope=quote(str(scope), safe=""),
            entry_id=quote(str(entry_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | None:
    if response.status_code == 204:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    scope: DeleteStaffIpAllowEntryScope,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any]:
    """Remove a staff allow-list entry.

     Removes it outright. On `staff_infra` this can remove the range you are connected from - the break-
    glass route back in is the Hetzner web console, not this API.

    Args:
        scope (DeleteStaffIpAllowEntryScope):
        entry_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        scope=scope,
        entry_id=entry_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    scope: DeleteStaffIpAllowEntryScope,
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any]:
    """Remove a staff allow-list entry.

     Removes it outright. On `staff_infra` this can remove the range you are connected from - the break-
    glass route back in is the Hetzner web console, not this API.

    Args:
        scope (DeleteStaffIpAllowEntryScope):
        entry_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        scope=scope,
        entry_id=entry_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
