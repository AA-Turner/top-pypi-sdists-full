from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ip_allow_entry import IpAllowEntry
from ...models.ip_allow_entry_write import IpAllowEntryWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entry_id: UUID,
    *,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ip-allow/{entry_id}".format(
            entry_id=quote(str(entry_id), safe=""),
        ),
        "params": params,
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
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[IpAllowEntry]:
    """Change an entry.

     Partial update. Disabling an entry (`enabled: false`) is the reversible way to narrow access during
    an incident - it keeps the range visible so you can see what you turned off, which a deletion does
    not.

    Args:
        entry_id (UUID):
        org_id (UUID | Unset):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IpAllowEntry]
    """

    kwargs = _get_kwargs(
        entry_id=entry_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> IpAllowEntry | None:
    """Change an entry.

     Partial update. Disabling an entry (`enabled: false`) is the reversible way to narrow access during
    an incident - it keeps the range visible so you can see what you turned off, which a deletion does
    not.

    Args:
        entry_id (UUID):
        org_id (UUID | Unset):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        IpAllowEntry
    """

    return sync_detailed(
        entry_id=entry_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[IpAllowEntry]:
    """Change an entry.

     Partial update. Disabling an entry (`enabled: false`) is the reversible way to narrow access during
    an incident - it keeps the range visible so you can see what you turned off, which a deletion does
    not.

    Args:
        entry_id (UUID):
        org_id (UUID | Unset):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IpAllowEntry]
    """

    kwargs = _get_kwargs(
        entry_id=entry_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entry_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> IpAllowEntry | None:
    """Change an entry.

     Partial update. Disabling an entry (`enabled: false`) is the reversible way to narrow access during
    an incident - it keeps the range visible so you can see what you turned off, which a deletion does
    not.

    Args:
        entry_id (UUID):
        org_id (UUID | Unset):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        IpAllowEntry
    """

    return (
        await asyncio_detailed(
            entry_id=entry_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
