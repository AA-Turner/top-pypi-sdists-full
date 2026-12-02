from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.paid_resource_list import PaidResourceList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/paid-resources",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaidResourceList | None:
    if response.status_code == 200:
        response_200 = PaidResourceList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PaidResourceList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PaidResourceList]:
    """Everything a supplier bills us for, and who in the platform uses it (staff).

     W43-71 (docs/711). An hourly sweep reads every Hetzner Cloud project, the Hetzner Robot account and
    every Cloudflare R2 bucket, and joins each billed thing to the platform's own records (cluster
    labels, CI runners, fleet hosts, compute customers, private-network gateways, restore points) or to
    a staff attribution.

    This endpoint reads the sweep's table and never calls a supplier. `accounts` says when each supplier
    account was last read, and an account that could not be read keeps its previous rows rather than
    reporting an empty bill. Totals are per currency and never summed across currencies; resources whose
    supplier states no price are counted in `unpriced`, never shown as free. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaidResourceList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PaidResourceList | None:
    """Everything a supplier bills us for, and who in the platform uses it (staff).

     W43-71 (docs/711). An hourly sweep reads every Hetzner Cloud project, the Hetzner Robot account and
    every Cloudflare R2 bucket, and joins each billed thing to the platform's own records (cluster
    labels, CI runners, fleet hosts, compute customers, private-network gateways, restore points) or to
    a staff attribution.

    This endpoint reads the sweep's table and never calls a supplier. `accounts` says when each supplier
    account was last read, and an account that could not be read keeps its previous rows rather than
    reporting an empty bill. Totals are per currency and never summed across currencies; resources whose
    supplier states no price are counted in `unpriced`, never shown as free. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaidResourceList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PaidResourceList]:
    """Everything a supplier bills us for, and who in the platform uses it (staff).

     W43-71 (docs/711). An hourly sweep reads every Hetzner Cloud project, the Hetzner Robot account and
    every Cloudflare R2 bucket, and joins each billed thing to the platform's own records (cluster
    labels, CI runners, fleet hosts, compute customers, private-network gateways, restore points) or to
    a staff attribution.

    This endpoint reads the sweep's table and never calls a supplier. `accounts` says when each supplier
    account was last read, and an account that could not be read keeps its previous rows rather than
    reporting an empty bill. Totals are per currency and never summed across currencies; resources whose
    supplier states no price are counted in `unpriced`, never shown as free. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaidResourceList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PaidResourceList | None:
    """Everything a supplier bills us for, and who in the platform uses it (staff).

     W43-71 (docs/711). An hourly sweep reads every Hetzner Cloud project, the Hetzner Robot account and
    every Cloudflare R2 bucket, and joins each billed thing to the platform's own records (cluster
    labels, CI runners, fleet hosts, compute customers, private-network gateways, restore points) or to
    a staff attribution.

    This endpoint reads the sweep's table and never calls a supplier. `accounts` says when each supplier
    account was last read, and an account that could not be read keeps its previous rows rather than
    reporting an empty bill. Totals are per currency and never summed across currencies; resources whose
    supplier states no price are counted in `unpriced`, never shown as free. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaidResourceList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
