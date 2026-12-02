from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_overview import ResellerOverview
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
        "url": "/v1/reseller/overview",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerOverview | None:
    if response.status_code == 200:
        response_200 = ResellerOverview.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerOverview]:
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
) -> Response[Error | ResellerOverview]:
    """Everything you have — every URL, credential and setting, in one read.

     The reseller reference card: the address your clients sign in at, the nameservers you hand them,
    your sending domain, your API base and key counts, where your clients' support goes, which product
    lines you sell, how many languages their panel offers, and how many client accounts you run. Every
    block carries the route that changes it, and the gaps (`gateway_gap`, `invoicing_gap`,
    `support.gap`) are reported as booleans so a screen can say what is missing rather than render a
    blank field. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerOverview]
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
) -> Error | ResellerOverview | None:
    """Everything you have — every URL, credential and setting, in one read.

     The reseller reference card: the address your clients sign in at, the nameservers you hand them,
    your sending domain, your API base and key counts, where your clients' support goes, which product
    lines you sell, how many languages their panel offers, and how many client accounts you run. Every
    block carries the route that changes it, and the gaps (`gateway_gap`, `invoicing_gap`,
    `support.gap`) are reported as booleans so a screen can say what is missing rather than render a
    blank field. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerOverview
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerOverview]:
    """Everything you have — every URL, credential and setting, in one read.

     The reseller reference card: the address your clients sign in at, the nameservers you hand them,
    your sending domain, your API base and key counts, where your clients' support goes, which product
    lines you sell, how many languages their panel offers, and how many client accounts you run. Every
    block carries the route that changes it, and the gaps (`gateway_gap`, `invoicing_gap`,
    `support.gap`) are reported as booleans so a screen can say what is missing rather than render a
    blank field. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerOverview]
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
) -> Error | ResellerOverview | None:
    """Everything you have — every URL, credential and setting, in one read.

     The reseller reference card: the address your clients sign in at, the nameservers you hand them,
    your sending domain, your API base and key counts, where your clients' support goes, which product
    lines you sell, how many languages their panel offers, and how many client accounts you run. Every
    block carries the route that changes it, and the gaps (`gateway_gap`, `invoicing_gap`,
    `support.gap`) are reported as booleans so a screen can say what is missing rather than render a
    blank field. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerOverview
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
