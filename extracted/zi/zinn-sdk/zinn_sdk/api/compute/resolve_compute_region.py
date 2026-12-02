from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_region_resolution_envelope import ComputeRegionResolutionEnvelope
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    location: str,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["location"] = location

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/regions/resolve",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeRegionResolutionEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = ComputeRegionResolutionEnvelope.from_dict(response.json())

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
) -> Response[ComputeRegionResolutionEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    location: str,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeRegionResolutionEnvelope | Error]:
    """Answer "can I have a machine in this place?" without placing anything.

     Free text — a city or a country — resolved against the regions available now.

    ⛔ **A place we do not serve is never silently replaced by one we do.** `status` is one of `exact`
    (build there — `match` is set), `nearest` (we know the place and do not serve it: `alternatives` are
    the closest regions, with great-circle distance and an estimated round trip), `country` (a country
    was named: `alternatives` are our regions in it, with no distance, because a country is not a point)
    or `unrecognised` (nothing is guessed). `requires_confirmation` is `true` for everything but
    `exact`, and the customer's own choice goes back through the ordinary order. `latency_ms` is an
    estimate from distance, never a measurement. Requires `sites.view`.

    Args:
        location (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeRegionResolutionEnvelope | Error]
    """

    kwargs = _get_kwargs(
        location=location,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    location: str,
    org_id: UUID | Unset = UNSET,
) -> ComputeRegionResolutionEnvelope | Error | None:
    """Answer "can I have a machine in this place?" without placing anything.

     Free text — a city or a country — resolved against the regions available now.

    ⛔ **A place we do not serve is never silently replaced by one we do.** `status` is one of `exact`
    (build there — `match` is set), `nearest` (we know the place and do not serve it: `alternatives` are
    the closest regions, with great-circle distance and an estimated round trip), `country` (a country
    was named: `alternatives` are our regions in it, with no distance, because a country is not a point)
    or `unrecognised` (nothing is guessed). `requires_confirmation` is `true` for everything but
    `exact`, and the customer's own choice goes back through the ordinary order. `latency_ms` is an
    estimate from distance, never a measurement. Requires `sites.view`.

    Args:
        location (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeRegionResolutionEnvelope | Error
    """

    return sync_detailed(
        client=client,
        location=location,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    location: str,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeRegionResolutionEnvelope | Error]:
    """Answer "can I have a machine in this place?" without placing anything.

     Free text — a city or a country — resolved against the regions available now.

    ⛔ **A place we do not serve is never silently replaced by one we do.** `status` is one of `exact`
    (build there — `match` is set), `nearest` (we know the place and do not serve it: `alternatives` are
    the closest regions, with great-circle distance and an estimated round trip), `country` (a country
    was named: `alternatives` are our regions in it, with no distance, because a country is not a point)
    or `unrecognised` (nothing is guessed). `requires_confirmation` is `true` for everything but
    `exact`, and the customer's own choice goes back through the ordinary order. `latency_ms` is an
    estimate from distance, never a measurement. Requires `sites.view`.

    Args:
        location (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeRegionResolutionEnvelope | Error]
    """

    kwargs = _get_kwargs(
        location=location,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    location: str,
    org_id: UUID | Unset = UNSET,
) -> ComputeRegionResolutionEnvelope | Error | None:
    """Answer "can I have a machine in this place?" without placing anything.

     Free text — a city or a country — resolved against the regions available now.

    ⛔ **A place we do not serve is never silently replaced by one we do.** `status` is one of `exact`
    (build there — `match` is set), `nearest` (we know the place and do not serve it: `alternatives` are
    the closest regions, with great-circle distance and an estimated round trip), `country` (a country
    was named: `alternatives` are our regions in it, with no distance, because a country is not a point)
    or `unrecognised` (nothing is guessed). `requires_confirmation` is `true` for everything but
    `exact`, and the customer's own choice goes back through the ordinary order. `latency_ms` is an
    estimate from distance, never a measurement. Requires `sites.view`.

    Args:
        location (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeRegionResolutionEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            location=location,
            org_id=org_id,
        )
    ).parsed
