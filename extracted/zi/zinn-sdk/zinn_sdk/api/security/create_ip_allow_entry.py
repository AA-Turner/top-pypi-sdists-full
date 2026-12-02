from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ip_allow_entry import IpAllowEntry
from ...models.ip_allow_entry_write import IpAllowEntryWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "method": "post",
        "url": "/v1/ip-allow",
        "params": params,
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
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[IpAllowEntry]:
    """Allow an address or range.

     Adds one entry. A bare address is normalised to a host network (`203.0.113.7` becomes
    `203.0.113.7/32`) so the list holds one shape and you cannot add the same fact twice in two
    spellings.

    `0.0.0.0/0` and `::/0` are refused, and so is any prefix broader than /8 (IPv4) or /32 (IPv6): an
    entry that admits the whole internet is the same as having no allow-list, while reading on screen as
    though something is protected.

    Args:
        org_id (UUID | Unset):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IpAllowEntry]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> IpAllowEntry | None:
    """Allow an address or range.

     Adds one entry. A bare address is normalised to a host network (`203.0.113.7` becomes
    `203.0.113.7/32`) so the list holds one shape and you cannot add the same fact twice in two
    spellings.

    `0.0.0.0/0` and `::/0` are refused, and so is any prefix broader than /8 (IPv4) or /32 (IPv6): an
    entry that admits the whole internet is the same as having no allow-list, while reading on screen as
    though something is protected.

    Args:
        org_id (UUID | Unset):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        IpAllowEntry
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[IpAllowEntry]:
    """Allow an address or range.

     Adds one entry. A bare address is normalised to a host network (`203.0.113.7` becomes
    `203.0.113.7/32`) so the list holds one shape and you cannot add the same fact twice in two
    spellings.

    `0.0.0.0/0` and `::/0` are refused, and so is any prefix broader than /8 (IPv4) or /32 (IPv6): an
    entry that admits the whole internet is the same as having no allow-list, while reading on screen as
    though something is protected.

    Args:
        org_id (UUID | Unset):
        body (IpAllowEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IpAllowEntry]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: IpAllowEntryWrite,
    org_id: UUID | Unset = UNSET,
) -> IpAllowEntry | None:
    """Allow an address or range.

     Adds one entry. A bare address is normalised to a host network (`203.0.113.7` becomes
    `203.0.113.7/32`) so the list holds one shape and you cannot add the same fact twice in two
    spellings.

    `0.0.0.0/0` and `::/0` are refused, and so is any prefix broader than /8 (IPv4) or /32 (IPv6): an
    entry that admits the whole internet is the same as having no allow-list, while reading on screen as
    though something is protected.

    Args:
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
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
