from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...models.order_compute_server_request import OrderComputeServerRequest
from ...types import Response


def _get_kwargs(
    *,
    body: OrderComputeServerRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/metered",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeServer | Error | None:
    if response.status_code == 202:
        response_202 = ComputeServer.from_dict(response.json())

        return response_202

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
) -> Response[ComputeServer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OrderComputeServerRequest,
) -> Response[ComputeServer | Error]:
    """Order a server paid for by the hour from the account balance.

     **Charges nothing now.** The same refusals as any order apply (verification, SSH keys, zones,
    sizes), and three more: the account must be active, the range must be one we hold the provider
    account for, and the balance must cover `min_funded_hours` (24) at the machine's rate. A first pay-
    by-the-hour order grants the one-time Cloud trial credit — $10, converted into the account's own
    currency — before that check. Every started hour is then rated at the pinned rate, never exceeding
    the monthly price in a calendar month, and drawn from the balance with tax as a `compute_usage`
    order. A machine with a one-off setup fee is charged that fee once, with its first settled hours,
    also when the request does not send `setup_fee_minor`; the balance must cover the fee too. Read the
    fee before ordering: `setup_fee_by_zone` or `cart_setup_fee_by_zone` of the size,
    `metered_setup_minor` of an auction offer. A card on file is never charged for these hours.
    `term_months` is ignored: a metered machine has no term.

    Args:
        body (OrderComputeServerRequest): ⛔ Shape only. Everything that decides whether the
            provider would accept the order — the provider, the zone, the size, the disk/bandwidth
            pair — is validated in the engine, because those rules must hold for a workflow activity
            and a management command too, and the sentence a customer reads must be the same whichever
            door they came through.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
    body: OrderComputeServerRequest,
) -> ComputeServer | Error | None:
    """Order a server paid for by the hour from the account balance.

     **Charges nothing now.** The same refusals as any order apply (verification, SSH keys, zones,
    sizes), and three more: the account must be active, the range must be one we hold the provider
    account for, and the balance must cover `min_funded_hours` (24) at the machine's rate. A first pay-
    by-the-hour order grants the one-time Cloud trial credit — $10, converted into the account's own
    currency — before that check. Every started hour is then rated at the pinned rate, never exceeding
    the monthly price in a calendar month, and drawn from the balance with tax as a `compute_usage`
    order. A machine with a one-off setup fee is charged that fee once, with its first settled hours,
    also when the request does not send `setup_fee_minor`; the balance must cover the fee too. Read the
    fee before ordering: `setup_fee_by_zone` or `cart_setup_fee_by_zone` of the size,
    `metered_setup_minor` of an auction offer. A card on file is never charged for these hours.
    `term_months` is ignored: a metered machine has no term.

    Args:
        body (OrderComputeServerRequest): ⛔ Shape only. Everything that decides whether the
            provider would accept the order — the provider, the zone, the size, the disk/bandwidth
            pair — is validated in the engine, because those rules must hold for a workflow activity
            and a management command too, and the sentence a customer reads must be the same whichever
            door they came through.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OrderComputeServerRequest,
) -> Response[ComputeServer | Error]:
    """Order a server paid for by the hour from the account balance.

     **Charges nothing now.** The same refusals as any order apply (verification, SSH keys, zones,
    sizes), and three more: the account must be active, the range must be one we hold the provider
    account for, and the balance must cover `min_funded_hours` (24) at the machine's rate. A first pay-
    by-the-hour order grants the one-time Cloud trial credit — $10, converted into the account's own
    currency — before that check. Every started hour is then rated at the pinned rate, never exceeding
    the monthly price in a calendar month, and drawn from the balance with tax as a `compute_usage`
    order. A machine with a one-off setup fee is charged that fee once, with its first settled hours,
    also when the request does not send `setup_fee_minor`; the balance must cover the fee too. Read the
    fee before ordering: `setup_fee_by_zone` or `cart_setup_fee_by_zone` of the size,
    `metered_setup_minor` of an auction offer. A card on file is never charged for these hours.
    `term_months` is ignored: a metered machine has no term.

    Args:
        body (OrderComputeServerRequest): ⛔ Shape only. Everything that decides whether the
            provider would accept the order — the provider, the zone, the size, the disk/bandwidth
            pair — is validated in the engine, because those rules must hold for a workflow activity
            and a management command too, and the sentence a customer reads must be the same whichever
            door they came through.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OrderComputeServerRequest,
) -> ComputeServer | Error | None:
    """Order a server paid for by the hour from the account balance.

     **Charges nothing now.** The same refusals as any order apply (verification, SSH keys, zones,
    sizes), and three more: the account must be active, the range must be one we hold the provider
    account for, and the balance must cover `min_funded_hours` (24) at the machine's rate. A first pay-
    by-the-hour order grants the one-time Cloud trial credit — $10, converted into the account's own
    currency — before that check. Every started hour is then rated at the pinned rate, never exceeding
    the monthly price in a calendar month, and drawn from the balance with tax as a `compute_usage`
    order. A machine with a one-off setup fee is charged that fee once, with its first settled hours,
    also when the request does not send `setup_fee_minor`; the balance must cover the fee too. Read the
    fee before ordering: `setup_fee_by_zone` or `cart_setup_fee_by_zone` of the size,
    `metered_setup_minor` of an auction offer. A card on file is never charged for these hours.
    `term_months` is ignored: a metered machine has no term.

    Args:
        body (OrderComputeServerRequest): ⛔ Shape only. Everything that decides whether the
            provider would accept the order — the provider, the zone, the size, the disk/bandwidth
            pair — is validated in the engine, because those rules must hold for a workflow activity
            and a management command too, and the sentence a customer reads must be the same whichever
            door they came through.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
