from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.record_marketplace_buyer_funds_check_body import RecordMarketplaceBuyerFundsCheckBody
from ...models.record_marketplace_buyer_funds_check_response_201 import RecordMarketplaceBuyerFundsCheckResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: RecordMarketplaceBuyerFundsCheckBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/buyer-funds-checks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RecordMarketplaceBuyerFundsCheckResponse201 | None:
    if response.status_code == 201:
        response_201 = RecordMarketplaceBuyerFundsCheckResponse201.from_dict(response.json())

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
) -> Response[Error | RecordMarketplaceBuyerFundsCheckResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordMarketplaceBuyerFundsCheckBody,
) -> Response[Error | RecordMarketplaceBuyerFundsCheckResponse201]:
    """Record that staff saw a buyer organisation's proof of funds (staff, audited).

     marketplace.manage. `amount_minor` is a whole number of minor units (a float or a string is
    refused), `currency` an ISO code, `valid_days` 1-365 (default 90). Opens data rooms whose asking
    price, in the same currency, it covers. Audited as `marketplace.data_room.funds_checked`.

    Args:
        body (RecordMarketplaceBuyerFundsCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordMarketplaceBuyerFundsCheckResponse201]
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
    body: RecordMarketplaceBuyerFundsCheckBody,
) -> Error | RecordMarketplaceBuyerFundsCheckResponse201 | None:
    """Record that staff saw a buyer organisation's proof of funds (staff, audited).

     marketplace.manage. `amount_minor` is a whole number of minor units (a float or a string is
    refused), `currency` an ISO code, `valid_days` 1-365 (default 90). Opens data rooms whose asking
    price, in the same currency, it covers. Audited as `marketplace.data_room.funds_checked`.

    Args:
        body (RecordMarketplaceBuyerFundsCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordMarketplaceBuyerFundsCheckResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordMarketplaceBuyerFundsCheckBody,
) -> Response[Error | RecordMarketplaceBuyerFundsCheckResponse201]:
    """Record that staff saw a buyer organisation's proof of funds (staff, audited).

     marketplace.manage. `amount_minor` is a whole number of minor units (a float or a string is
    refused), `currency` an ISO code, `valid_days` 1-365 (default 90). Opens data rooms whose asking
    price, in the same currency, it covers. Audited as `marketplace.data_room.funds_checked`.

    Args:
        body (RecordMarketplaceBuyerFundsCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordMarketplaceBuyerFundsCheckResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RecordMarketplaceBuyerFundsCheckBody,
) -> Error | RecordMarketplaceBuyerFundsCheckResponse201 | None:
    """Record that staff saw a buyer organisation's proof of funds (staff, audited).

     marketplace.manage. `amount_minor` is a whole number of minor units (a float or a string is
    refused), `currency` an ISO code, `valid_days` 1-365 (default 90). Opens data rooms whose asking
    price, in the same currency, it covers. Audited as `marketplace.data_room.funds_checked`.

    Args:
        body (RecordMarketplaceBuyerFundsCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordMarketplaceBuyerFundsCheckResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
