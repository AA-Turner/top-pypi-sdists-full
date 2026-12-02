from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_product_watch import SeoProductWatch
from ...models.seo_product_watch_input import SeoProductWatchInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoProductWatchInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/products/watches",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoProductWatch | None:
    if response.status_code == 201:
        response_201 = SeoProductWatch.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoProductWatch]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoProductWatchInput,
) -> Response[Error | SeoProductWatch]:
    """Put a credit tool on a schedule. Spends credits on each run.

     Needs `seo.spend`. The first run is taken by the next hourly sweep (it is the baseline the alerts
    compare with), then one every `cadence_days`. Each run is paid like `runSeoProduct`; when the
    balance cannot pay, the tool is PAUSED (nothing spent, nothing dropped, one notice) and carries on
    by itself after a top-up.

    Args:
        body (SeoProductWatchInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductWatch]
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
    client: AuthenticatedClient,
    body: SeoProductWatchInput,
) -> Error | SeoProductWatch | None:
    """Put a credit tool on a schedule. Spends credits on each run.

     Needs `seo.spend`. The first run is taken by the next hourly sweep (it is the baseline the alerts
    compare with), then one every `cadence_days`. Each run is paid like `runSeoProduct`; when the
    balance cannot pay, the tool is PAUSED (nothing spent, nothing dropped, one notice) and carries on
    by itself after a top-up.

    Args:
        body (SeoProductWatchInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductWatch
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoProductWatchInput,
) -> Response[Error | SeoProductWatch]:
    """Put a credit tool on a schedule. Spends credits on each run.

     Needs `seo.spend`. The first run is taken by the next hourly sweep (it is the baseline the alerts
    compare with), then one every `cadence_days`. Each run is paid like `runSeoProduct`; when the
    balance cannot pay, the tool is PAUSED (nothing spent, nothing dropped, one notice) and carries on
    by itself after a top-up.

    Args:
        body (SeoProductWatchInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductWatch]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoProductWatchInput,
) -> Error | SeoProductWatch | None:
    """Put a credit tool on a schedule. Spends credits on each run.

     Needs `seo.spend`. The first run is taken by the next hourly sweep (it is the baseline the alerts
    compare with), then one every `cadence_days`. Each run is paid like `runSeoProduct`; when the
    balance cannot pay, the tool is PAUSED (nothing spent, nothing dropped, one notice) and carries on
    by itself after a top-up.

    Args:
        body (SeoProductWatchInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductWatch
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
