from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_bulk_power_request import ComputeBulkPowerRequest
from ...models.compute_bulk_power_result import ComputeBulkPowerResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ComputeBulkPowerRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/bulk-power",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeBulkPowerResult | Error | None:
    if response.status_code == 202:
        response_202 = ComputeBulkPowerResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeBulkPowerResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeBulkPowerRequest,
) -> Response[ComputeBulkPowerResult | Error]:
    """Start, stop or reboot many servers at once.

     P3-162. Answers at once which of the chosen servers were accepted and which were refused, each
    refusal with the same sentence the single power button gives (not active, suspended, on hold for
    billing, stopped by the traffic cap). A server that is not the caller's, or does not exist, is
    refused `not_found` and named, never dropped. The accepted servers are powered in the background,
    one task each; the server list shows each one's transitional state (`starting`, `stopping`,
    `rebooting`) as its request reaches the provider. At most 1000 servers per request (a selection, not
    a cap on the work: a bigger fleet is sent in more requests). Requires `sites.view` **and**
    `sites.restart`, like the single route.

    Args:
        body (ComputeBulkPowerRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeBulkPowerResult | Error]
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
    body: ComputeBulkPowerRequest,
) -> ComputeBulkPowerResult | Error | None:
    """Start, stop or reboot many servers at once.

     P3-162. Answers at once which of the chosen servers were accepted and which were refused, each
    refusal with the same sentence the single power button gives (not active, suspended, on hold for
    billing, stopped by the traffic cap). A server that is not the caller's, or does not exist, is
    refused `not_found` and named, never dropped. The accepted servers are powered in the background,
    one task each; the server list shows each one's transitional state (`starting`, `stopping`,
    `rebooting`) as its request reaches the provider. At most 1000 servers per request (a selection, not
    a cap on the work: a bigger fleet is sent in more requests). Requires `sites.view` **and**
    `sites.restart`, like the single route.

    Args:
        body (ComputeBulkPowerRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeBulkPowerResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeBulkPowerRequest,
) -> Response[ComputeBulkPowerResult | Error]:
    """Start, stop or reboot many servers at once.

     P3-162. Answers at once which of the chosen servers were accepted and which were refused, each
    refusal with the same sentence the single power button gives (not active, suspended, on hold for
    billing, stopped by the traffic cap). A server that is not the caller's, or does not exist, is
    refused `not_found` and named, never dropped. The accepted servers are powered in the background,
    one task each; the server list shows each one's transitional state (`starting`, `stopping`,
    `rebooting`) as its request reaches the provider. At most 1000 servers per request (a selection, not
    a cap on the work: a bigger fleet is sent in more requests). Requires `sites.view` **and**
    `sites.restart`, like the single route.

    Args:
        body (ComputeBulkPowerRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeBulkPowerResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeBulkPowerRequest,
) -> ComputeBulkPowerResult | Error | None:
    """Start, stop or reboot many servers at once.

     P3-162. Answers at once which of the chosen servers were accepted and which were refused, each
    refusal with the same sentence the single power button gives (not active, suspended, on hold for
    billing, stopped by the traffic cap). A server that is not the caller's, or does not exist, is
    refused `not_found` and named, never dropped. The accepted servers are powered in the background,
    one task each; the server list shows each one's transitional state (`starting`, `stopping`,
    `rebooting`) as its request reaches the provider. At most 1000 servers per request (a selection, not
    a cap on the work: a bigger fleet is sent in more requests). Requires `sites.view` **and**
    `sites.restart`, like the single route.

    Args:
        body (ComputeBulkPowerRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeBulkPowerResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
