from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_vps_addon_options_response_200 import GetVpsAddonOptionsResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    size: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["size"] = size

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/vps/options",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetVpsAddonOptionsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetVpsAddonOptionsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetVpsAddonOptionsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    size: str,
) -> Response[Error | GetVpsAddonOptionsResponse200]:
    """The paid options a VPS of a given size can carry.

     cPanel licences, backup tiers and additional disks, **already filtered to what this machine size can
    actually take** — with our price on each, in integer minor units.

    ⛔⛔ **Filtered, not merely listed, and the filtering is the point.** this platform refuses cPanel
    below 2 GB of memory and price backups per machine size, so an unfiltered menu is a set of choices
    the vendor rejects *after* the customer has configured and paid. Their own order form disables
    exactly these; this endpoint is how ours does the same.

    ⛔ `resizable` is `false` on this range and its `resize_reason` says why: this platform publishes no
    operation that changes a VPS's processor or memory after purchase. Disk, cPanel and backups are all
    separately purchasable; the machine itself is not. Requires `sites.view`.

    Args:
        size (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetVpsAddonOptionsResponse200]
    """

    kwargs = _get_kwargs(
        size=size,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    size: str,
) -> Error | GetVpsAddonOptionsResponse200 | None:
    """The paid options a VPS of a given size can carry.

     cPanel licences, backup tiers and additional disks, **already filtered to what this machine size can
    actually take** — with our price on each, in integer minor units.

    ⛔⛔ **Filtered, not merely listed, and the filtering is the point.** this platform refuses cPanel
    below 2 GB of memory and price backups per machine size, so an unfiltered menu is a set of choices
    the vendor rejects *after* the customer has configured and paid. Their own order form disables
    exactly these; this endpoint is how ours does the same.

    ⛔ `resizable` is `false` on this range and its `resize_reason` says why: this platform publishes no
    operation that changes a VPS's processor or memory after purchase. Disk, cPanel and backups are all
    separately purchasable; the machine itself is not. Requires `sites.view`.

    Args:
        size (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetVpsAddonOptionsResponse200
    """

    return sync_detailed(
        client=client,
        size=size,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    size: str,
) -> Response[Error | GetVpsAddonOptionsResponse200]:
    """The paid options a VPS of a given size can carry.

     cPanel licences, backup tiers and additional disks, **already filtered to what this machine size can
    actually take** — with our price on each, in integer minor units.

    ⛔⛔ **Filtered, not merely listed, and the filtering is the point.** this platform refuses cPanel
    below 2 GB of memory and price backups per machine size, so an unfiltered menu is a set of choices
    the vendor rejects *after* the customer has configured and paid. Their own order form disables
    exactly these; this endpoint is how ours does the same.

    ⛔ `resizable` is `false` on this range and its `resize_reason` says why: this platform publishes no
    operation that changes a VPS's processor or memory after purchase. Disk, cPanel and backups are all
    separately purchasable; the machine itself is not. Requires `sites.view`.

    Args:
        size (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetVpsAddonOptionsResponse200]
    """

    kwargs = _get_kwargs(
        size=size,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    size: str,
) -> Error | GetVpsAddonOptionsResponse200 | None:
    """The paid options a VPS of a given size can carry.

     cPanel licences, backup tiers and additional disks, **already filtered to what this machine size can
    actually take** — with our price on each, in integer minor units.

    ⛔⛔ **Filtered, not merely listed, and the filtering is the point.** this platform refuses cPanel
    below 2 GB of memory and price backups per machine size, so an unfiltered menu is a set of choices
    the vendor rejects *after* the customer has configured and paid. Their own order form disables
    exactly these; this endpoint is how ours does the same.

    ⛔ `resizable` is `false` on this range and its `resize_reason` says why: this platform publishes no
    operation that changes a VPS's processor or memory after purchase. Disk, cPanel and backups are all
    separately purchasable; the machine itself is not. Requires `sites.view`.

    Args:
        size (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetVpsAddonOptionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            size=size,
        )
    ).parsed
