from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_offer_list import ComputeOfferList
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
        "url": "/v1/compute/offers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeOfferList | Error | None:
    if response.status_code == 200:
        response_200 = ComputeOfferList.from_dict(response.json())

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
) -> Response[ComputeOfferList | Error]:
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
) -> Response[ComputeOfferList | Error]:
    """List the dedicated server-auction machines on sale now, at our price.

     One-of-a-kind dedicated machines, each priced at quote time from its live measured cost (monthly,
    USD) beside its one-off setup fee. An offer can be sold to someone else at any second: the list is
    live, and a basket line holds the quoted figure for `lock_seconds` while the offer stands at the
    same cost, is re-priced when it changes, and refuses with the sold-out sentence when it is gone. Add
    one to the basket as a `compute_server` line with `plan_code` `metal_offer`, the offer's `spec` and
    `zone`. An organisation whose range has no account behind it gets an empty list. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeOfferList | Error]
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
) -> ComputeOfferList | Error | None:
    """List the dedicated server-auction machines on sale now, at our price.

     One-of-a-kind dedicated machines, each priced at quote time from its live measured cost (monthly,
    USD) beside its one-off setup fee. An offer can be sold to someone else at any second: the list is
    live, and a basket line holds the quoted figure for `lock_seconds` while the offer stands at the
    same cost, is re-priced when it changes, and refuses with the sold-out sentence when it is gone. Add
    one to the basket as a `compute_server` line with `plan_code` `metal_offer`, the offer's `spec` and
    `zone`. An organisation whose range has no account behind it gets an empty list. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeOfferList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeOfferList | Error]:
    """List the dedicated server-auction machines on sale now, at our price.

     One-of-a-kind dedicated machines, each priced at quote time from its live measured cost (monthly,
    USD) beside its one-off setup fee. An offer can be sold to someone else at any second: the list is
    live, and a basket line holds the quoted figure for `lock_seconds` while the offer stands at the
    same cost, is re-priced when it changes, and refuses with the sold-out sentence when it is gone. Add
    one to the basket as a `compute_server` line with `plan_code` `metal_offer`, the offer's `spec` and
    `zone`. An organisation whose range has no account behind it gets an empty list. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeOfferList | Error]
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
) -> ComputeOfferList | Error | None:
    """List the dedicated server-auction machines on sale now, at our price.

     One-of-a-kind dedicated machines, each priced at quote time from its live measured cost (monthly,
    USD) beside its one-off setup fee. An offer can be sold to someone else at any second: the list is
    live, and a basket line holds the quoted figure for `lock_seconds` while the offer stands at the
    same cost, is re-priced when it changes, and refuses with the sold-out sentence when it is gone. Add
    one to the basket as a `compute_server` line with `plan_code` `metal_offer`, the offer's `spec` and
    `zone`. An organisation whose range has no account behind it gets an empty list. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeOfferList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
