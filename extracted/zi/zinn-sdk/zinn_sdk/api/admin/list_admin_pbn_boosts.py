from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_pbn_boost_list import AdminPbnBoostList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/pbn-boosts",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPbnBoostList | Error | None:
    if response.status_code == 200:
        response_200 = AdminPbnBoostList.from_dict(response.json())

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
) -> Response[AdminPbnBoostList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPbnBoostList | Error]:
    """Every account with a PBN Performance Boost, and the servers sites wait on (staff).

     One row per boosted organization with its level, what it is billed, its PBN site count and how many
    of its sites have the boost or wait for room. `waiting_by_server` names each server with sites
    waiting — waiting sites are billed, so each one is capacity to add or a site to move (`docs/897`).
    Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPbnBoostList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminPbnBoostList | Error | None:
    """Every account with a PBN Performance Boost, and the servers sites wait on (staff).

     One row per boosted organization with its level, what it is billed, its PBN site count and how many
    of its sites have the boost or wait for room. `waiting_by_server` names each server with sites
    waiting — waiting sites are billed, so each one is capacity to add or a site to move (`docs/897`).
    Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPbnBoostList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPbnBoostList | Error]:
    """Every account with a PBN Performance Boost, and the servers sites wait on (staff).

     One row per boosted organization with its level, what it is billed, its PBN site count and how many
    of its sites have the boost or wait for room. `waiting_by_server` names each server with sites
    waiting — waiting sites are billed, so each one is capacity to add or a site to move (`docs/897`).
    Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPbnBoostList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminPbnBoostList | Error | None:
    """Every account with a PBN Performance Boost, and the servers sites wait on (staff).

     One row per boosted organization with its level, what it is billed, its PBN site count and how many
    of its sites have the boost or wait for room. `waiting_by_server` names each server with sites
    waiting — waiting sites are billed, so each one is capacity to add or a site to move (`docs/897`).
    Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPbnBoostList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
