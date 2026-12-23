from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.search_seo_local_listings_categories_response_200 import SearchSeoLocalListingsCategoriesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    country: str,
    q: str | Unset = UNSET,
    business_name: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["country"] = country

    params["q"] = q

    params["business_name"] = business_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/local-listings/categories",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SearchSeoLocalListingsCategoriesResponse200 | None:
    if response.status_code == 200:
        response_200 = SearchSeoLocalListingsCategoriesResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SearchSeoLocalListingsCategoriesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    country: str,
    q: str | Unset = UNSET,
    business_name: str | Unset = UNSET,
) -> Response[Error | SearchSeoLocalListingsCategoriesResponse200]:
    """Search the directory business categories for a country, with a suggested default.

     `suggested` is the category sharing the most words with `business_name`; the customer confirms or
    changes it and staff check it. Refused `422 country_invalid`; `503 categories_unavailable` when the
    directory supplier cannot be reached.

    Args:
        country (str):  Example: GBR.
        q (str | Unset):
        business_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SearchSeoLocalListingsCategoriesResponse200]
    """

    kwargs = _get_kwargs(
        country=country,
        q=q,
        business_name=business_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    country: str,
    q: str | Unset = UNSET,
    business_name: str | Unset = UNSET,
) -> Error | SearchSeoLocalListingsCategoriesResponse200 | None:
    """Search the directory business categories for a country, with a suggested default.

     `suggested` is the category sharing the most words with `business_name`; the customer confirms or
    changes it and staff check it. Refused `422 country_invalid`; `503 categories_unavailable` when the
    directory supplier cannot be reached.

    Args:
        country (str):  Example: GBR.
        q (str | Unset):
        business_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SearchSeoLocalListingsCategoriesResponse200
    """

    return sync_detailed(
        client=client,
        country=country,
        q=q,
        business_name=business_name,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    country: str,
    q: str | Unset = UNSET,
    business_name: str | Unset = UNSET,
) -> Response[Error | SearchSeoLocalListingsCategoriesResponse200]:
    """Search the directory business categories for a country, with a suggested default.

     `suggested` is the category sharing the most words with `business_name`; the customer confirms or
    changes it and staff check it. Refused `422 country_invalid`; `503 categories_unavailable` when the
    directory supplier cannot be reached.

    Args:
        country (str):  Example: GBR.
        q (str | Unset):
        business_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SearchSeoLocalListingsCategoriesResponse200]
    """

    kwargs = _get_kwargs(
        country=country,
        q=q,
        business_name=business_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    country: str,
    q: str | Unset = UNSET,
    business_name: str | Unset = UNSET,
) -> Error | SearchSeoLocalListingsCategoriesResponse200 | None:
    """Search the directory business categories for a country, with a suggested default.

     `suggested` is the category sharing the most words with `business_name`; the customer confirms or
    changes it and staff check it. Refused `422 country_invalid`; `503 categories_unavailable` when the
    directory supplier cannot be reached.

    Args:
        country (str):  Example: GBR.
        q (str | Unset):
        business_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SearchSeoLocalListingsCategoriesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            country=country,
            q=q,
            business_name=business_name,
        )
    ).parsed
