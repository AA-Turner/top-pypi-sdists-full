from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_ai_client_adjustment import ResellerAiClientAdjustment
from ...models.reseller_ai_client_adjustment_result import ResellerAiClientAdjustmentResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id_path: UUID,
    *,
    body: ResellerAiClientAdjustment,
    org_id_query: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id_query: str | Unset = UNSET
    if not isinstance(org_id_query, Unset):
        json_org_id_query = str(org_id_query)
    params["org_id"] = json_org_id_query

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/ai/credits/clients/{org_id_path}".format(
            org_id_path=quote(str(org_id_path), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerAiClientAdjustmentResult | None:
    if response.status_code == 200:
        response_200 = ResellerAiClientAdjustmentResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerAiClientAdjustmentResult]:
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
    body: ResellerAiClientAdjustment,
    org_id_query: UUID | Unset = UNSET,
) -> Response[Error | ResellerAiClientAdjustmentResult]:
    """Give one of your clients AI credit, or take unspent credit back.

     Moves credit between your pool and one client's balance in one transaction: a positive
    `delta_micros` gives, a negative one takes back.

    A client who has already **spent** the credit cannot be taken below zero — the request is refused
    and names what is left. A client that is not yours is refused with the same code and message as one
    that does not exist, so this cannot be used to discover whether an organization id is real.

    This is the manual route, for a trial, a goodwill gesture, or a bundle sold offline. The self-serve
    route is your client buying a pack from you, which draws on the same pool. Requires
    `reseller.manage`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerAiClientAdjustment):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerAiClientAdjustmentResult]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        body=body,
        org_id_query=org_id_query,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerAiClientAdjustment,
    org_id_query: UUID | Unset = UNSET,
) -> Error | ResellerAiClientAdjustmentResult | None:
    """Give one of your clients AI credit, or take unspent credit back.

     Moves credit between your pool and one client's balance in one transaction: a positive
    `delta_micros` gives, a negative one takes back.

    A client who has already **spent** the credit cannot be taken below zero — the request is refused
    and names what is left. A client that is not yours is refused with the same code and message as one
    that does not exist, so this cannot be used to discover whether an organization id is real.

    This is the manual route, for a trial, a goodwill gesture, or a bundle sold offline. The self-serve
    route is your client buying a pack from you, which draws on the same pool. Requires
    `reseller.manage`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerAiClientAdjustment):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerAiClientAdjustmentResult
    """

    return sync_detailed(
        org_id_path=org_id_path,
        client=client,
        body=body,
        org_id_query=org_id_query,
    ).parsed


async def asyncio_detailed(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerAiClientAdjustment,
    org_id_query: UUID | Unset = UNSET,
) -> Response[Error | ResellerAiClientAdjustmentResult]:
    """Give one of your clients AI credit, or take unspent credit back.

     Moves credit between your pool and one client's balance in one transaction: a positive
    `delta_micros` gives, a negative one takes back.

    A client who has already **spent** the credit cannot be taken below zero — the request is refused
    and names what is left. A client that is not yours is refused with the same code and message as one
    that does not exist, so this cannot be used to discover whether an organization id is real.

    This is the manual route, for a trial, a goodwill gesture, or a bundle sold offline. The self-serve
    route is your client buying a pack from you, which draws on the same pool. Requires
    `reseller.manage`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerAiClientAdjustment):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerAiClientAdjustmentResult]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        body=body,
        org_id_query=org_id_query,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerAiClientAdjustment,
    org_id_query: UUID | Unset = UNSET,
) -> Error | ResellerAiClientAdjustmentResult | None:
    """Give one of your clients AI credit, or take unspent credit back.

     Moves credit between your pool and one client's balance in one transaction: a positive
    `delta_micros` gives, a negative one takes back.

    A client who has already **spent** the credit cannot be taken below zero — the request is refused
    and names what is left. A client that is not yours is refused with the same code and message as one
    that does not exist, so this cannot be used to discover whether an organization id is real.

    This is the manual route, for a trial, a goodwill gesture, or a bundle sold offline. The self-serve
    route is your client buying a pack from you, which draws on the same pool. Requires
    `reseller.manage`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerAiClientAdjustment):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerAiClientAdjustmentResult
    """

    return (
        await asyncio_detailed(
            org_id_path=org_id_path,
            client=client,
            body=body,
            org_id_query=org_id_query,
        )
    ).parsed
