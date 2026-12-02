from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_list import ComputeServerList
from ...models.error import Error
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
        "url": "/v1/compute/servers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerList | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerList | Error]:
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
) -> Response[ComputeServerList | Error]:
    """List the servers in scope.

     Every machine the caller can see, or — with `?org_id=` — one organisation's. The scoped form is what
    a reseller's console sends. An organisation outside the readable scope narrows to nothing rather
    than `403`-ing, exactly as `listSites` does: a `403` would confirm the organisation exists.

    ⛔ **Resolved from our own rows, not from the provider's listing**, which is every customer on the
    reseller account. `status` is ours (how far the order got) and `power_state` is the machine's (what
    it is doing now); they are separate facts and rounding the provider's word into ours would silently
    make an unrecognised state `active`, which is what unlocks the power and resize controls. `operable`
    is read rather than re-derived from `status`, so a screen never offers a control the engine refuses.

    Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerList | Error]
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
) -> ComputeServerList | Error | None:
    """List the servers in scope.

     Every machine the caller can see, or — with `?org_id=` — one organisation's. The scoped form is what
    a reseller's console sends. An organisation outside the readable scope narrows to nothing rather
    than `403`-ing, exactly as `listSites` does: a `403` would confirm the organisation exists.

    ⛔ **Resolved from our own rows, not from the provider's listing**, which is every customer on the
    reseller account. `status` is ours (how far the order got) and `power_state` is the machine's (what
    it is doing now); they are separate facts and rounding the provider's word into ours would silently
    make an unrecognised state `active`, which is what unlocks the power and resize controls. `operable`
    is read rather than re-derived from `status`, so a screen never offers a control the engine refuses.

    Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeServerList | Error]:
    """List the servers in scope.

     Every machine the caller can see, or — with `?org_id=` — one organisation's. The scoped form is what
    a reseller's console sends. An organisation outside the readable scope narrows to nothing rather
    than `403`-ing, exactly as `listSites` does: a `403` would confirm the organisation exists.

    ⛔ **Resolved from our own rows, not from the provider's listing**, which is every customer on the
    reseller account. `status` is ours (how far the order got) and `power_state` is the machine's (what
    it is doing now); they are separate facts and rounding the provider's word into ours would silently
    make an unrecognised state `active`, which is what unlocks the power and resize controls. `operable`
    is read rather than re-derived from `status`, so a screen never offers a control the engine refuses.

    Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerList | Error]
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
) -> ComputeServerList | Error | None:
    """List the servers in scope.

     Every machine the caller can see, or — with `?org_id=` — one organisation's. The scoped form is what
    a reseller's console sends. An organisation outside the readable scope narrows to nothing rather
    than `403`-ing, exactly as `listSites` does: a `403` would confirm the organisation exists.

    ⛔ **Resolved from our own rows, not from the provider's listing**, which is every customer on the
    reseller account. `status` is ours (how far the order got) and `power_state` is the machine's (what
    it is doing now); they are separate facts and rounding the provider's word into ours would silently
    make an unrecognised state `active`, which is what unlocks the power and resize controls. `operable`
    is read rather than re-derived from `status`, so a screen never offers a control the engine refuses.

    Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
