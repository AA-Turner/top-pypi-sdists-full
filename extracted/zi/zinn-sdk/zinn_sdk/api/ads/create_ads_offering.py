from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_offering import AdsOffering
from ...models.ads_offering_input import AdsOfferingInput
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdsOfferingInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/offerings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsOffering | Error | None:
    if response.status_code == 201:
        response_201 = AdsOffering.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsOffering | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsOfferingInput,
) -> Response[AdsOffering | Error]:
    """Add one thing the organisation advertises.

     Gated on `ads.manage`; audit action `ads.offering_create`. `domains` are derived from `urls` and
    used to match imported campaigns. `monthly_budget_minor` (integer minor units of `currency`) is this
    offering's own ceiling beside the account's.

    Args:
        body (AdsOfferingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOffering | Error]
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
    body: AdsOfferingInput,
) -> AdsOffering | Error | None:
    """Add one thing the organisation advertises.

     Gated on `ads.manage`; audit action `ads.offering_create`. `domains` are derived from `urls` and
    used to match imported campaigns. `monthly_budget_minor` (integer minor units of `currency`) is this
    offering's own ceiling beside the account's.

    Args:
        body (AdsOfferingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOffering | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsOfferingInput,
) -> Response[AdsOffering | Error]:
    """Add one thing the organisation advertises.

     Gated on `ads.manage`; audit action `ads.offering_create`. `domains` are derived from `urls` and
    used to match imported campaigns. `monthly_budget_minor` (integer minor units of `currency`) is this
    offering's own ceiling beside the account's.

    Args:
        body (AdsOfferingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOffering | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdsOfferingInput,
) -> AdsOffering | Error | None:
    """Add one thing the organisation advertises.

     Gated on `ads.manage`; audit action `ads.offering_create`. `domains` are derived from `urls` and
    used to match imported campaigns. `monthly_budget_minor` (integer minor units of `currency`) is this
    offering's own ceiling beside the account's.

    Args:
        body (AdsOfferingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOffering | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
