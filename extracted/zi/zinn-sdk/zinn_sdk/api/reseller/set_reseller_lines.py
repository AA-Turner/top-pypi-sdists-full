from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_line_list import ResellerLineList
from ...models.reseller_line_write import ResellerLineWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerLineWrite,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/reseller/lines",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerLineList | None:
    if response.status_code == 200:
        response_200 = ResellerLineList.from_dict(response.json())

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
) -> Response[Error | ResellerLineList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerLineWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerLineList]:
    """Turn product lines on or off for your clients.

     Send the complete set of line codes you are turning **off**; anything not listed is on. A line that
    is off cannot be bought by your clients through any route — it is hidden from their catalogue and
    refused at the basket, not merely unadvertised. Clients already on a plan in that line keep it and
    keep renewing; only new orders are refused. You cannot turn off every line at once — ask us to pause
    your programme instead. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerLineWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerLineList]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerLineWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerLineList | None:
    """Turn product lines on or off for your clients.

     Send the complete set of line codes you are turning **off**; anything not listed is on. A line that
    is off cannot be bought by your clients through any route — it is hidden from their catalogue and
    refused at the basket, not merely unadvertised. Clients already on a plan in that line keep it and
    keep renewing; only new orders are refused. You cannot turn off every line at once — ask us to pause
    your programme instead. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerLineWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerLineList
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerLineWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerLineList]:
    """Turn product lines on or off for your clients.

     Send the complete set of line codes you are turning **off**; anything not listed is on. A line that
    is off cannot be bought by your clients through any route — it is hidden from their catalogue and
    refused at the basket, not merely unadvertised. Clients already on a plan in that line keep it and
    keep renewing; only new orders are refused. You cannot turn off every line at once — ask us to pause
    your programme instead. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerLineWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerLineList]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerLineWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerLineList | None:
    """Turn product lines on or off for your clients.

     Send the complete set of line codes you are turning **off**; anything not listed is on. A line that
    is off cannot be bought by your clients through any route — it is hidden from their catalogue and
    refused at the basket, not merely unadvertised. Clients already on a plan in that line keep it and
    keep renewing; only new orders are refused. You cannot turn off every line at once — ask us to pause
    your programme instead. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerLineWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerLineList
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
