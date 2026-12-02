from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_marketplace_amazon_report_switch_response_200 import GetMarketplaceAmazonReportSwitchResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/amazon-report-switch",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetMarketplaceAmazonReportSwitchResponse200 | None:
    if response.status_code == 200:
        response_200 = GetMarketplaceAmazonReportSwitchResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetMarketplaceAmazonReportSwitchResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetMarketplaceAmazonReportSwitchResponse200]:
    """The Amazon-report upload switch and the listings it opens to (staff).

     s1014 L69 (docs/1068 §4). `listings` counts Amazon FBA listings by state — the population that could
    upload once the switch is on. Turning it on sends nothing to anybody: the feature is pull-only.
    marketplace.view or marketplace.manage.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceAmazonReportSwitchResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetMarketplaceAmazonReportSwitchResponse200 | None:
    """The Amazon-report upload switch and the listings it opens to (staff).

     s1014 L69 (docs/1068 §4). `listings` counts Amazon FBA listings by state — the population that could
    upload once the switch is on. Turning it on sends nothing to anybody: the feature is pull-only.
    marketplace.view or marketplace.manage.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceAmazonReportSwitchResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetMarketplaceAmazonReportSwitchResponse200]:
    """The Amazon-report upload switch and the listings it opens to (staff).

     s1014 L69 (docs/1068 §4). `listings` counts Amazon FBA listings by state — the population that could
    upload once the switch is on. Turning it on sends nothing to anybody: the feature is pull-only.
    marketplace.view or marketplace.manage.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceAmazonReportSwitchResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetMarketplaceAmazonReportSwitchResponse200 | None:
    """The Amazon-report upload switch and the listings it opens to (staff).

     s1014 L69 (docs/1068 §4). `listings` counts Amazon FBA listings by state — the population that could
    upload once the switch is on. Turning it on sends nothing to anybody: the feature is pull-only.
    marketplace.view or marketplace.manage.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceAmazonReportSwitchResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
