from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_region_list import ComputeRegionList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    country: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["country"] = country

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/regions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeRegionList | Error | None:
    if response.status_code == 200:
        response_200 = ComputeRegionList.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeRegionList | Error]:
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
    country: str | Unset = UNSET,
) -> Response[ComputeRegionList | Error]:
    """List the cloud regions a machine can be bought in right now.

     Every region of the Zinn® Cloud range that is both **buildable** (the live catalogue lists a machine
    size there) and **sold** (an orderable size carries a price there). Either alone is a region a
    customer could choose and then not buy, so neither is enough on its own.

    A region is a city identified by `slug`; the client translates it. `zone` and `provider` are echoed
    only so an order form can send the choice back to `POST /v1/compute/servers`. `closest` is the
    available region nearest the visitor's country (a geo hint, `null` when the country is unknown), for
    the order screen's "closest to you" default. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        country (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeRegionList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        country=country,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    country: str | Unset = UNSET,
) -> ComputeRegionList | Error | None:
    """List the cloud regions a machine can be bought in right now.

     Every region of the Zinn® Cloud range that is both **buildable** (the live catalogue lists a machine
    size there) and **sold** (an orderable size carries a price there). Either alone is a region a
    customer could choose and then not buy, so neither is enough on its own.

    A region is a city identified by `slug`; the client translates it. `zone` and `provider` are echoed
    only so an order form can send the choice back to `POST /v1/compute/servers`. `closest` is the
    available region nearest the visitor's country (a geo hint, `null` when the country is unknown), for
    the order screen's "closest to you" default. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        country (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeRegionList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        country=country,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    country: str | Unset = UNSET,
) -> Response[ComputeRegionList | Error]:
    """List the cloud regions a machine can be bought in right now.

     Every region of the Zinn® Cloud range that is both **buildable** (the live catalogue lists a machine
    size there) and **sold** (an orderable size carries a price there). Either alone is a region a
    customer could choose and then not buy, so neither is enough on its own.

    A region is a city identified by `slug`; the client translates it. `zone` and `provider` are echoed
    only so an order form can send the choice back to `POST /v1/compute/servers`. `closest` is the
    available region nearest the visitor's country (a geo hint, `null` when the country is unknown), for
    the order screen's "closest to you" default. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        country (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeRegionList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        country=country,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    country: str | Unset = UNSET,
) -> ComputeRegionList | Error | None:
    """List the cloud regions a machine can be bought in right now.

     Every region of the Zinn® Cloud range that is both **buildable** (the live catalogue lists a machine
    size there) and **sold** (an orderable size carries a price there). Either alone is a region a
    customer could choose and then not buy, so neither is enough on its own.

    A region is a city identified by `slug`; the client translates it. `zone` and `provider` are echoed
    only so an order form can send the choice back to `POST /v1/compute/servers`. `closest` is the
    available region nearest the visitor's country (a geo hint, `null` when the country is unknown), for
    the order screen's "closest to you" default. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        country (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeRegionList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            country=country,
        )
    ).parsed
