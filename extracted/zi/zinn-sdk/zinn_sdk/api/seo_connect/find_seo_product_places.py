from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_product_places import SeoProductPlaces
from ...models.seo_product_places_input import SeoProductPlacesInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoProductPlacesInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/products/places",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoProductPlaces | None:
    if response.status_code == 200:
        response_200 = SeoProductPlaces.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoProductPlaces]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoProductPlacesInput,
) -> Response[Error | SeoProductPlaces]:
    """Find a business on Google Maps, to pick "this is my business". Free to the site.

     Candidates only — a shared trading name must be confirmed by the person. Used by the local rank grid
    (its centre and its Google id) and by Google reviews (its place id). Limited per site as a runaway
    guard.

    Args:
        body (SeoProductPlacesInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductPlaces]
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
    body: SeoProductPlacesInput,
) -> Error | SeoProductPlaces | None:
    """Find a business on Google Maps, to pick "this is my business". Free to the site.

     Candidates only — a shared trading name must be confirmed by the person. Used by the local rank grid
    (its centre and its Google id) and by Google reviews (its place id). Limited per site as a runaway
    guard.

    Args:
        body (SeoProductPlacesInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductPlaces
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoProductPlacesInput,
) -> Response[Error | SeoProductPlaces]:
    """Find a business on Google Maps, to pick "this is my business". Free to the site.

     Candidates only — a shared trading name must be confirmed by the person. Used by the local rank grid
    (its centre and its Google id) and by Google reviews (its place id). Limited per site as a runaway
    guard.

    Args:
        body (SeoProductPlacesInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductPlaces]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoProductPlacesInput,
) -> Error | SeoProductPlaces | None:
    """Find a business on Google Maps, to pick "this is my business". Free to the site.

     Candidates only — a shared trading name must be confirmed by the person. Used by the local rank grid
    (its centre and its Google id) and by Google reviews (its place id). Limited per site as a runaway
    guard.

    Args:
        body (SeoProductPlacesInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductPlaces
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
