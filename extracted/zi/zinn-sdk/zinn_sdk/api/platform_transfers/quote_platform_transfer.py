from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.transfer_quote import TransferQuote
from ...models.transfer_quote_request import TransferQuoteRequest
from ...types import Response


def _get_kwargs(
    *,
    body: TransferQuoteRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/platform-transfers/quote",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TransferQuote | None:
    if response.status_code == 200:
        response_200 = TransferQuote.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TransferQuote]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TransferQuoteRequest,
) -> Response[Error | TransferQuote]:
    """Price a transfer without buying it.

     The calculator: the price of this exact move (platforms, counts, add-ons and aftercare). Creates
    nothing and charges nothing. Requires `billing.view`. `422` when the exact move cannot be priced
    automatically (usually an add-on that is not available between the two platforms) or the calculator
    is briefly busy; the message says which.

    Args:
        body (TransferQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TransferQuote]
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
    body: TransferQuoteRequest,
) -> Error | TransferQuote | None:
    """Price a transfer without buying it.

     The calculator: the price of this exact move (platforms, counts, add-ons and aftercare). Creates
    nothing and charges nothing. Requires `billing.view`. `422` when the exact move cannot be priced
    automatically (usually an add-on that is not available between the two platforms) or the calculator
    is briefly busy; the message says which.

    Args:
        body (TransferQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TransferQuote
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TransferQuoteRequest,
) -> Response[Error | TransferQuote]:
    """Price a transfer without buying it.

     The calculator: the price of this exact move (platforms, counts, add-ons and aftercare). Creates
    nothing and charges nothing. Requires `billing.view`. `422` when the exact move cannot be priced
    automatically (usually an add-on that is not available between the two platforms) or the calculator
    is briefly busy; the message says which.

    Args:
        body (TransferQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TransferQuote]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TransferQuoteRequest,
) -> Error | TransferQuote | None:
    """Price a transfer without buying it.

     The calculator: the price of this exact move (platforms, counts, add-ons and aftercare). Creates
    nothing and charges nothing. Requires `billing.view`. `422` when the exact move cannot be priced
    automatically (usually an add-on that is not available between the two platforms) or the calculator
    is briefly busy; the message says which.

    Args:
        body (TransferQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TransferQuote
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
