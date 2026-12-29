from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_transfer import PlatformTransfer
from ...models.platform_transfer_create import PlatformTransferCreate
from ...types import Response


def _get_kwargs(
    *,
    body: PlatformTransferCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/platform-transfers",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformTransfer | None:
    if response.status_code == 201:
        response_201 = PlatformTransfer.from_dict(response.json())

        return response_201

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
) -> Response[Error | PlatformTransfer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferCreate,
) -> Response[Error | PlatformTransfer]:
    """Book a platform transfer (nothing is charged yet).

     Creates the request in `draft` at the calculator's price for the same move. **No money moves here**
    — call `payPlatformTransfer` to charge it. Store logins are not taken here; they go through
    `updatePlatformTransferIntake`. The row is written before the charge on purpose: a declined card
    then leaves a visible `payment_failed` transfer rather than a charge for a job nobody can see.
    Requires `billing.view`.

    Args:
        body (PlatformTransferCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformTransfer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferCreate,
) -> Error | PlatformTransfer | None:
    """Book a platform transfer (nothing is charged yet).

     Creates the request in `draft` at the calculator's price for the same move. **No money moves here**
    — call `payPlatformTransfer` to charge it. Store logins are not taken here; they go through
    `updatePlatformTransferIntake`. The row is written before the charge on purpose: a declined card
    then leaves a visible `payment_failed` transfer rather than a charge for a job nobody can see.
    Requires `billing.view`.

    Args:
        body (PlatformTransferCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformTransfer
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferCreate,
) -> Response[Error | PlatformTransfer]:
    """Book a platform transfer (nothing is charged yet).

     Creates the request in `draft` at the calculator's price for the same move. **No money moves here**
    — call `payPlatformTransfer` to charge it. Store logins are not taken here; they go through
    `updatePlatformTransferIntake`. The row is written before the charge on purpose: a declined card
    then leaves a visible `payment_failed` transfer rather than a charge for a job nobody can see.
    Requires `billing.view`.

    Args:
        body (PlatformTransferCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformTransfer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferCreate,
) -> Error | PlatformTransfer | None:
    """Book a platform transfer (nothing is charged yet).

     Creates the request in `draft` at the calculator's price for the same move. **No money moves here**
    — call `payPlatformTransfer` to charge it. Store logins are not taken here; they go through
    `updatePlatformTransferIntake`. The row is written before the charge on purpose: a declined card
    then leaves a visible `payment_failed` transfer rather than a charge for a job nobody can see.
    Requires `billing.view`.

    Args:
        body (PlatformTransferCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformTransfer
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
