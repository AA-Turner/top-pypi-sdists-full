from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.search_seo_offer_domains_body import SearchSeoOfferDomainsBody
from ...models.seo_offer_domain_results import SeoOfferDomainResults
from ...types import Response


def _get_kwargs(
    *,
    body: SearchSeoOfferDomainsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/offers/domains/search",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoOfferDomainResults | None:
    if response.status_code == 200:
        response_200 = SeoOfferDomainResults.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoOfferDomainResults]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SearchSeoOfferDomainsBody,
) -> Response[Error | SeoOfferDomainResults]:
    """Is a domain free, and what does it cost to register for a year?

     The dashboard's own availability check and price rows, on a short list of extensions (at most 12
    names). Spends nothing.

    Args:
        body (SearchSeoOfferDomainsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOfferDomainResults]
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
    body: SearchSeoOfferDomainsBody,
) -> Error | SeoOfferDomainResults | None:
    """Is a domain free, and what does it cost to register for a year?

     The dashboard's own availability check and price rows, on a short list of extensions (at most 12
    names). Spends nothing.

    Args:
        body (SearchSeoOfferDomainsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOfferDomainResults
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SearchSeoOfferDomainsBody,
) -> Response[Error | SeoOfferDomainResults]:
    """Is a domain free, and what does it cost to register for a year?

     The dashboard's own availability check and price rows, on a short list of extensions (at most 12
    names). Spends nothing.

    Args:
        body (SearchSeoOfferDomainsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoOfferDomainResults]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SearchSeoOfferDomainsBody,
) -> Error | SeoOfferDomainResults | None:
    """Is a domain free, and what does it cost to register for a year?

     The dashboard's own availability check and price rows, on a short list of extensions (at most 12
    names). Spends nothing.

    Args:
        body (SearchSeoOfferDomainsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoOfferDomainResults
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
