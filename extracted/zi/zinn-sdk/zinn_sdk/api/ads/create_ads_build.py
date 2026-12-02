from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_build import AdsBuild
from ...models.create_ads_build_body import CreateAdsBuildBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateAdsBuildBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/builds",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsBuild | Error | None:
    if response.status_code == 201:
        response_201 = AdsBuild.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsBuild | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsBuildBody,
) -> Response[AdsBuild | Error]:
    """Start a Simple-mode plan from a website, a monthly budget and markets.

     Gated on `ads.manage`; audit action `ads.build_create`. Records the inputs and starts the site scan
    as a Temporal workflow (status `scanning` -> `scanned`), in which the AI pre-fills `offer` ("what do
    you sell") from the site. `monthly_budget_minor` is integer minor units of `currency` (§2.8);
    `markets` are 1-8 `{country: ISO 3166-1 alpha-2, language}` pairs Google Ads can target. Nothing
    reaches Google.

    Args:
        body (CreateAdsBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBuild | Error]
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
    body: CreateAdsBuildBody,
) -> AdsBuild | Error | None:
    """Start a Simple-mode plan from a website, a monthly budget and markets.

     Gated on `ads.manage`; audit action `ads.build_create`. Records the inputs and starts the site scan
    as a Temporal workflow (status `scanning` -> `scanned`), in which the AI pre-fills `offer` ("what do
    you sell") from the site. `monthly_budget_minor` is integer minor units of `currency` (§2.8);
    `markets` are 1-8 `{country: ISO 3166-1 alpha-2, language}` pairs Google Ads can target. Nothing
    reaches Google.

    Args:
        body (CreateAdsBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBuild | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsBuildBody,
) -> Response[AdsBuild | Error]:
    """Start a Simple-mode plan from a website, a monthly budget and markets.

     Gated on `ads.manage`; audit action `ads.build_create`. Records the inputs and starts the site scan
    as a Temporal workflow (status `scanning` -> `scanned`), in which the AI pre-fills `offer` ("what do
    you sell") from the site. `monthly_budget_minor` is integer minor units of `currency` (§2.8);
    `markets` are 1-8 `{country: ISO 3166-1 alpha-2, language}` pairs Google Ads can target. Nothing
    reaches Google.

    Args:
        body (CreateAdsBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBuild | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsBuildBody,
) -> AdsBuild | Error | None:
    """Start a Simple-mode plan from a website, a monthly budget and markets.

     Gated on `ads.manage`; audit action `ads.build_create`. Records the inputs and starts the site scan
    as a Temporal workflow (status `scanning` -> `scanned`), in which the AI pre-fills `offer` ("what do
    you sell") from the site. `monthly_budget_minor` is integer minor units of `currency` (§2.8);
    `markets` are 1-8 `{country: ISO 3166-1 alpha-2, language}` pairs Google Ads can target. Nothing
    reaches Google.

    Args:
        body (CreateAdsBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBuild | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
