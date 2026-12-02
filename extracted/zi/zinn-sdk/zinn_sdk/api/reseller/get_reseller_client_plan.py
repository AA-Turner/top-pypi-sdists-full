from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_client_plan import ResellerClientPlan
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id_path: UUID,
    *,
    org_id_query: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id_query: str | Unset = UNSET
    if not isinstance(org_id_query, Unset):
        json_org_id_query = str(org_id_query)
    params["org_id"] = json_org_id_query

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/reseller/clients/{org_id_path}/plan".format(
            org_id_path=quote(str(org_id_path), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerClientPlan | None:
    if response.status_code == 200:
        response_200 = ResellerClientPlan.from_dict(response.json())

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
) -> Response[Error | ResellerClientPlan]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id_query: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | ResellerClientPlan]:
    """Which plan this client is on, and what it costs you.

     The client's live plan, or nulls when they are not on one yet. `wholesale_amount_minor` is what
    Zinn® charges **you** per period for it — integer minor units, `null` and never `0` when the
    catalogue does not price it in the currency asked for. Requires `reseller.view`. An organization
    that is not one of your clients is a `404`, not a `403`, so this cannot be used to discover that an
    organization exists.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientPlan]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        org_id_query=org_id_query,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id_query: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | ResellerClientPlan | None:
    """Which plan this client is on, and what it costs you.

     The client's live plan, or nulls when they are not on one yet. `wholesale_amount_minor` is what
    Zinn® charges **you** per period for it — integer minor units, `null` and never `0` when the
    catalogue does not price it in the currency asked for. Requires `reseller.view`. An organization
    that is not one of your clients is a `404`, not a `403`, so this cannot be used to discover that an
    organization exists.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientPlan
    """

    return sync_detailed(
        org_id_path=org_id_path,
        client=client,
        org_id_query=org_id_query,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id_query: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | ResellerClientPlan]:
    """Which plan this client is on, and what it costs you.

     The client's live plan, or nulls when they are not on one yet. `wholesale_amount_minor` is what
    Zinn® charges **you** per period for it — integer minor units, `null` and never `0` when the
    catalogue does not price it in the currency asked for. Requires `reseller.view`. An organization
    that is not one of your clients is a `404`, not a `403`, so this cannot be used to discover that an
    organization exists.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientPlan]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        org_id_query=org_id_query,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id_query: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | ResellerClientPlan | None:
    """Which plan this client is on, and what it costs you.

     The client's live plan, or nulls when they are not on one yet. `wholesale_amount_minor` is what
    Zinn® charges **you** per period for it — integer minor units, `null` and never `0` when the
    catalogue does not price it in the currency asked for. Requires `reseller.view`. An organization
    that is not one of your clients is a `404`, not a `403`, so this cannot be used to discover that an
    organization exists.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientPlan
    """

    return (
        await asyncio_detailed(
            org_id_path=org_id_path,
            client=client,
            org_id_query=org_id_query,
            currency=currency,
        )
    ).parsed
