from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_domain_search_request import BulkDomainSearchRequest
from ...models.bulk_domain_search_results import BulkDomainSearchResults
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: BulkDomainSearchRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/search/bulk",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BulkDomainSearchResults | Error | None:
    if response.status_code == 200:
        response_200 = BulkDomainSearchResults.from_dict(response.json())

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
) -> Response[BulkDomainSearchResults | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkDomainSearchRequest,
) -> Response[BulkDomainSearchResults | Error]:
    """Search availability for a pasted list of names.

     P3-142 (V1 parity). Takes up to 200 names (one per pasted line). A dotted name is checked as one
    exact FQDN; a bare name is checked across `tlds`, or across the three most popular extensions when
    none are given. The whole list is answered by ONE registrar availability call, never one per name;
    names are de-duplicated in paste order. A line that cannot be a domain name is returned in `invalid`
    rather than failing the paste. Same result rows, tokens, prices and rate limit as `searchDomains`.
    Requires `sites.view`.

    Args:
        body (BulkDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkDomainSearchResults | Error]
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
    body: BulkDomainSearchRequest,
) -> BulkDomainSearchResults | Error | None:
    """Search availability for a pasted list of names.

     P3-142 (V1 parity). Takes up to 200 names (one per pasted line). A dotted name is checked as one
    exact FQDN; a bare name is checked across `tlds`, or across the three most popular extensions when
    none are given. The whole list is answered by ONE registrar availability call, never one per name;
    names are de-duplicated in paste order. A line that cannot be a domain name is returned in `invalid`
    rather than failing the paste. Same result rows, tokens, prices and rate limit as `searchDomains`.
    Requires `sites.view`.

    Args:
        body (BulkDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkDomainSearchResults | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkDomainSearchRequest,
) -> Response[BulkDomainSearchResults | Error]:
    """Search availability for a pasted list of names.

     P3-142 (V1 parity). Takes up to 200 names (one per pasted line). A dotted name is checked as one
    exact FQDN; a bare name is checked across `tlds`, or across the three most popular extensions when
    none are given. The whole list is answered by ONE registrar availability call, never one per name;
    names are de-duplicated in paste order. A line that cannot be a domain name is returned in `invalid`
    rather than failing the paste. Same result rows, tokens, prices and rate limit as `searchDomains`.
    Requires `sites.view`.

    Args:
        body (BulkDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkDomainSearchResults | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BulkDomainSearchRequest,
) -> BulkDomainSearchResults | Error | None:
    """Search availability for a pasted list of names.

     P3-142 (V1 parity). Takes up to 200 names (one per pasted line). A dotted name is checked as one
    exact FQDN; a bare name is checked across `tlds`, or across the three most popular extensions when
    none are given. The whole list is answered by ONE registrar availability call, never one per name;
    names are de-duplicated in paste order. A line that cannot be a domain name is returned in `invalid`
    rather than failing the paste. Same result rows, tokens, prices and rate limit as `searchDomains`.
    Requires `sites.view`.

    Args:
        body (BulkDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkDomainSearchResults | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
