from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_listing_list import SeoAutopilotListingList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    brand_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_brand_id: str | Unset = UNSET
    if not isinstance(brand_id, Unset):
        json_brand_id = str(brand_id)
    params["brand_id"] = json_brand_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/listings",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotListingList | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotListingList.from_dict(response.json())

        return response_200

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
) -> Response[Error | SeoAutopilotListingList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    brand_id: UUID | Unset = UNSET,
) -> Response[Error | SeoAutopilotListingList]:
    """Where the organisation's brands are listed, and the steps waiting on it.

     One row per brand per listing source with its state, live URL and NAP score, plus the open steps
    only the customer can do (a phone code, a postcard) with the source's page; steps our staff do
    (`for_staff`, SEOAUTO r24) are never listed. Filter by `brand_id`. First 200 rows by source; `total`
    counts all. Spends nothing.

    Args:
        brand_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotListingList]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    brand_id: UUID | Unset = UNSET,
) -> Error | SeoAutopilotListingList | None:
    """Where the organisation's brands are listed, and the steps waiting on it.

     One row per brand per listing source with its state, live URL and NAP score, plus the open steps
    only the customer can do (a phone code, a postcard) with the source's page; steps our staff do
    (`for_staff`, SEOAUTO r24) are never listed. Filter by `brand_id`. First 200 rows by source; `total`
    counts all. Spends nothing.

    Args:
        brand_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotListingList
    """

    return sync_detailed(
        client=client,
        brand_id=brand_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    brand_id: UUID | Unset = UNSET,
) -> Response[Error | SeoAutopilotListingList]:
    """Where the organisation's brands are listed, and the steps waiting on it.

     One row per brand per listing source with its state, live URL and NAP score, plus the open steps
    only the customer can do (a phone code, a postcard) with the source's page; steps our staff do
    (`for_staff`, SEOAUTO r24) are never listed. Filter by `brand_id`. First 200 rows by source; `total`
    counts all. Spends nothing.

    Args:
        brand_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotListingList]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    brand_id: UUID | Unset = UNSET,
) -> Error | SeoAutopilotListingList | None:
    """Where the organisation's brands are listed, and the steps waiting on it.

     One row per brand per listing source with its state, live URL and NAP score, plus the open steps
    only the customer can do (a phone code, a postcard) with the source's page; steps our staff do
    (`for_staff`, SEOAUTO r24) are never listed. Filter by `brand_id`. First 200 rows by source; `total`
    counts all. Spends nothing.

    Args:
        brand_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotListingList
    """

    return (
        await asyncio_detailed(
            client=client,
            brand_id=brand_id,
        )
    ).parsed
