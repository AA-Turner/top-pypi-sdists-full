from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.quote_request import QuoteRequest
from ...models.quote_status_input import QuoteStatusInput
from ...types import Response


def _get_kwargs(
    quote_id: UUID,
    *,
    body: QuoteStatusInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/quotes/{quote_id}/status".format(
            quote_id=quote(str(quote_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | QuoteRequest | None:
    if response.status_code == 200:
        response_200 = QuoteRequest.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | QuoteRequest]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    quote_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: QuoteStatusInput,
) -> Response[Error | QuoteRequest]:
    """Record what we told the customer.

     Staff only, `quotes.manage`.

    ⛔ A named verb rather than a `PATCH {"status": ...}`: recording a quote and **billing** one are
    different levels of trust and are separately audited, and a generic status write would let one
    client drive both by sending a string.

    ⛔⛔ `won` and `lost` are terminal. A reopened request keeps a figure nobody agreed to, and a reopened
    `won` has an order behind it — so reopening would offer to bill the same work twice.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (QuoteStatusInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteRequest]
    """

    kwargs = _get_kwargs(
        quote_id=quote_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    quote_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: QuoteStatusInput,
) -> Error | QuoteRequest | None:
    """Record what we told the customer.

     Staff only, `quotes.manage`.

    ⛔ A named verb rather than a `PATCH {"status": ...}`: recording a quote and **billing** one are
    different levels of trust and are separately audited, and a generic status write would let one
    client drive both by sending a string.

    ⛔⛔ `won` and `lost` are terminal. A reopened request keeps a figure nobody agreed to, and a reopened
    `won` has an order behind it — so reopening would offer to bill the same work twice.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (QuoteStatusInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteRequest
    """

    return sync_detailed(
        quote_id=quote_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    quote_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: QuoteStatusInput,
) -> Response[Error | QuoteRequest]:
    """Record what we told the customer.

     Staff only, `quotes.manage`.

    ⛔ A named verb rather than a `PATCH {"status": ...}`: recording a quote and **billing** one are
    different levels of trust and are separately audited, and a generic status write would let one
    client drive both by sending a string.

    ⛔⛔ `won` and `lost` are terminal. A reopened request keeps a figure nobody agreed to, and a reopened
    `won` has an order behind it — so reopening would offer to bill the same work twice.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (QuoteStatusInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteRequest]
    """

    kwargs = _get_kwargs(
        quote_id=quote_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    quote_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: QuoteStatusInput,
) -> Error | QuoteRequest | None:
    """Record what we told the customer.

     Staff only, `quotes.manage`.

    ⛔ A named verb rather than a `PATCH {"status": ...}`: recording a quote and **billing** one are
    different levels of trust and are separately audited, and a generic status write would let one
    client drive both by sending a string.

    ⛔⛔ `won` and `lost` are terminal. A reopened request keeps a figure nobody agreed to, and a reopened
    `won` has an order behind it — so reopening would offer to bill the same work twice.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (QuoteStatusInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteRequest
    """

    return (
        await asyncio_detailed(
            quote_id=quote_id,
            client=client,
            body=body,
        )
    ).parsed
