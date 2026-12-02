from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.private_network_read import PrivateNetworkRead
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
        "url": "/v1/private-network",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PrivateNetworkRead | None:
    if response.status_code == 200:
        response_200 = PrivateNetworkRead.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PrivateNetworkRead]:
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
) -> Response[Error | PrivateNetworkRead]:
    """The organisation's private access network.

     The org's dedicated egress address, the region it lives in, and every device enrolled on it. Gated
    on `sites.view`.

    ⛔ **This is not a browsing VPN.** A device reaches the customer's own estate and nothing else — the
    issued configuration carries no default route — so no third-party traffic ever leaves a Zinn®
    address. The product exists so a team can add ONE stable address to their SSH/SFTP allow-lists
    (`/v1/ip-allow`) instead of chasing changing home and mobile addresses.

    200 with `network: null` when the organisation has not bought the product, or when `org_id` names an
    organisation outside the caller's subtree (the two read the same, never a 403). Deliberately null
    rather than an empty network: a shell would make the screen look like something they own that does
    nothing. (It was a 404 until NIGHTFIX1114 PNEMPTY; a normal "not bought" answer logged a console
    error on every load.)

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivateNetworkRead]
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
) -> Error | PrivateNetworkRead | None:
    """The organisation's private access network.

     The org's dedicated egress address, the region it lives in, and every device enrolled on it. Gated
    on `sites.view`.

    ⛔ **This is not a browsing VPN.** A device reaches the customer's own estate and nothing else — the
    issued configuration carries no default route — so no third-party traffic ever leaves a Zinn®
    address. The product exists so a team can add ONE stable address to their SSH/SFTP allow-lists
    (`/v1/ip-allow`) instead of chasing changing home and mobile addresses.

    200 with `network: null` when the organisation has not bought the product, or when `org_id` names an
    organisation outside the caller's subtree (the two read the same, never a 403). Deliberately null
    rather than an empty network: a shell would make the screen look like something they own that does
    nothing. (It was a 404 until NIGHTFIX1114 PNEMPTY; a normal "not bought" answer logged a console
    error on every load.)

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivateNetworkRead
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PrivateNetworkRead]:
    """The organisation's private access network.

     The org's dedicated egress address, the region it lives in, and every device enrolled on it. Gated
    on `sites.view`.

    ⛔ **This is not a browsing VPN.** A device reaches the customer's own estate and nothing else — the
    issued configuration carries no default route — so no third-party traffic ever leaves a Zinn®
    address. The product exists so a team can add ONE stable address to their SSH/SFTP allow-lists
    (`/v1/ip-allow`) instead of chasing changing home and mobile addresses.

    200 with `network: null` when the organisation has not bought the product, or when `org_id` names an
    organisation outside the caller's subtree (the two read the same, never a 403). Deliberately null
    rather than an empty network: a shell would make the screen look like something they own that does
    nothing. (It was a 404 until NIGHTFIX1114 PNEMPTY; a normal "not bought" answer logged a console
    error on every load.)

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivateNetworkRead]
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
) -> Error | PrivateNetworkRead | None:
    """The organisation's private access network.

     The org's dedicated egress address, the region it lives in, and every device enrolled on it. Gated
    on `sites.view`.

    ⛔ **This is not a browsing VPN.** A device reaches the customer's own estate and nothing else — the
    issued configuration carries no default route — so no third-party traffic ever leaves a Zinn®
    address. The product exists so a team can add ONE stable address to their SSH/SFTP allow-lists
    (`/v1/ip-allow`) instead of chasing changing home and mobile addresses.

    200 with `network: null` when the organisation has not bought the product, or when `org_id` names an
    organisation outside the caller's subtree (the two read the same, never a 403). Deliberately null
    rather than an empty network: a shell would make the screen look like something they own that does
    nothing. (It was a 404 until NIGHTFIX1114 PNEMPTY; a normal "not bought" answer logged a console
    error on every load.)

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivateNetworkRead
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
