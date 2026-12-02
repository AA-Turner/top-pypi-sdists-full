from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_ip_allow_entries_response_200 import ListIpAllowEntriesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ip-allow",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ListIpAllowEntriesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListIpAllowEntriesResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ListIpAllowEntriesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ListIpAllowEntriesResponse200]:
    """Which addresses may open a shell on your sites.

     Your organisation's SSH/SFTP allow-list (#1493). While it is EMPTY your sites are reachable from
    anywhere; adding the first entry is what turns the restriction on.

    `restricted` says which of those two states you are in, in so many words. A client that inferred it
    from an empty array would be guessing at the difference between "open to the whole internet" and
    "locked down", which are opposite facts.

    `staff_ranges` is a COUNT, not the addresses. Zinn® support and provisioning are unioned into the
    effective list so a narrow entry of yours cannot lock us out of the site you have just called us
    about - but our infrastructure's ranges are not published to tenants.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListIpAllowEntriesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> ListIpAllowEntriesResponse200 | None:
    """Which addresses may open a shell on your sites.

     Your organisation's SSH/SFTP allow-list (#1493). While it is EMPTY your sites are reachable from
    anywhere; adding the first entry is what turns the restriction on.

    `restricted` says which of those two states you are in, in so many words. A client that inferred it
    from an empty array would be guessing at the difference between "open to the whole internet" and
    "locked down", which are opposite facts.

    `staff_ranges` is a COUNT, not the addresses. Zinn® support and provisioning are unioned into the
    effective list so a narrow entry of yours cannot lock us out of the site you have just called us
    about - but our infrastructure's ranges are not published to tenants.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListIpAllowEntriesResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ListIpAllowEntriesResponse200]:
    """Which addresses may open a shell on your sites.

     Your organisation's SSH/SFTP allow-list (#1493). While it is EMPTY your sites are reachable from
    anywhere; adding the first entry is what turns the restriction on.

    `restricted` says which of those two states you are in, in so many words. A client that inferred it
    from an empty array would be guessing at the difference between "open to the whole internet" and
    "locked down", which are opposite facts.

    `staff_ranges` is a COUNT, not the addresses. Zinn® support and provisioning are unioned into the
    effective list so a narrow entry of yours cannot lock us out of the site you have just called us
    about - but our infrastructure's ranges are not published to tenants.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListIpAllowEntriesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> ListIpAllowEntriesResponse200 | None:
    """Which addresses may open a shell on your sites.

     Your organisation's SSH/SFTP allow-list (#1493). While it is EMPTY your sites are reachable from
    anywhere; adding the first entry is what turns the restriction on.

    `restricted` says which of those two states you are in, in so many words. A client that inferred it
    from an empty array would be guessing at the difference between "open to the whole internet" and
    "locked down", which are opposite facts.

    `staff_ranges` is a COUNT, not the addresses. Zinn® support and provisioning are unioned into the
    effective list so a narrow entry of yours cannot lock us out of the site you have just called us
    about - but our infrastructure's ranges are not published to tenants.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListIpAllowEntriesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
