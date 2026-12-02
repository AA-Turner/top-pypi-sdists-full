from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_search_request import DomainSearchRequest
from ...models.domain_search_results import DomainSearchResults
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainSearchRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/search",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainSearchResults | Error | None:
    if response.status_code == 200:
        response_200 = DomainSearchResults.from_dict(response.json())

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
) -> Response[DomainSearchResults | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainSearchRequest,
) -> Response[DomainSearchResults | Error]:
    """Search domain availability.

     Checks availability + price for candidate names and returns a signed **availability token** for each
    name that is available in a TLD we offer. The token is what a `domain_register` cart line carries;
    checkout re-verifies it (a stale/taken one → `409`, no charge) — so registration/transfer happen
    through the cart/checkout flow, and this is the "find one to buy" half. A dotted `query` is checked
    as one exact FQDN; a bare name is checked across the requested `tlds` (or every offered TLD when
    none are given). Rate-limited. Requires `sites.view`. A `query` that cannot be a domain name
    (spaces, a label over 63 characters, a leading/trailing hyphen, an empty label) is `422` with
    refusal `refusal.domains.domainName`, before any registrar is asked; an internationalised name is
    judged by its IDNA A-label.

    Args:
        body (DomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchResults | Error]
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
    body: DomainSearchRequest,
) -> DomainSearchResults | Error | None:
    """Search domain availability.

     Checks availability + price for candidate names and returns a signed **availability token** for each
    name that is available in a TLD we offer. The token is what a `domain_register` cart line carries;
    checkout re-verifies it (a stale/taken one → `409`, no charge) — so registration/transfer happen
    through the cart/checkout flow, and this is the "find one to buy" half. A dotted `query` is checked
    as one exact FQDN; a bare name is checked across the requested `tlds` (or every offered TLD when
    none are given). Rate-limited. Requires `sites.view`. A `query` that cannot be a domain name
    (spaces, a label over 63 characters, a leading/trailing hyphen, an empty label) is `422` with
    refusal `refusal.domains.domainName`, before any registrar is asked; an internationalised name is
    judged by its IDNA A-label.

    Args:
        body (DomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchResults | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainSearchRequest,
) -> Response[DomainSearchResults | Error]:
    """Search domain availability.

     Checks availability + price for candidate names and returns a signed **availability token** for each
    name that is available in a TLD we offer. The token is what a `domain_register` cart line carries;
    checkout re-verifies it (a stale/taken one → `409`, no charge) — so registration/transfer happen
    through the cart/checkout flow, and this is the "find one to buy" half. A dotted `query` is checked
    as one exact FQDN; a bare name is checked across the requested `tlds` (or every offered TLD when
    none are given). Rate-limited. Requires `sites.view`. A `query` that cannot be a domain name
    (spaces, a label over 63 characters, a leading/trailing hyphen, an empty label) is `422` with
    refusal `refusal.domains.domainName`, before any registrar is asked; an internationalised name is
    judged by its IDNA A-label.

    Args:
        body (DomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchResults | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainSearchRequest,
) -> DomainSearchResults | Error | None:
    """Search domain availability.

     Checks availability + price for candidate names and returns a signed **availability token** for each
    name that is available in a TLD we offer. The token is what a `domain_register` cart line carries;
    checkout re-verifies it (a stale/taken one → `409`, no charge) — so registration/transfer happen
    through the cart/checkout flow, and this is the "find one to buy" half. A dotted `query` is checked
    as one exact FQDN; a bare name is checked across the requested `tlds` (or every offered TLD when
    none are given). Rate-limited. Requires `sites.view`. A `query` that cannot be a domain name
    (spaces, a label over 63 characters, a leading/trailing hyphen, an empty label) is `422` with
    refusal `refusal.domains.domainName`, before any registrar is asked; an internationalised name is
    judged by its IDNA A-label.

    Args:
        body (DomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchResults | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
