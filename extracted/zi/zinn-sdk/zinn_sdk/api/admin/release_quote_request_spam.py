from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.quote_request import QuoteRequest
from ...types import Response


def _get_kwargs(
    quote_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/quotes/{quote_id}/not-spam".format(
            quote_id=quote(str(quote_id), safe=""),
        ),
    }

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
) -> Response[Error | QuoteRequest]:
    """The spam filter was wrong - put this enquiry in the queue.

     Staff only, `quotes.manage`. Clears `spam` on an enquiry the filter held (owner, 2026-10-11) and
    sends what it never got: the office copy and the sender's confirmation, exactly once (a second call
    changes nothing and sends nothing). Audited as `quote.spam_released`.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteRequest]
    """

    kwargs = _get_kwargs(
        quote_id=quote_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    quote_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | QuoteRequest | None:
    """The spam filter was wrong - put this enquiry in the queue.

     Staff only, `quotes.manage`. Clears `spam` on an enquiry the filter held (owner, 2026-10-11) and
    sends what it never got: the office copy and the sender's confirmation, exactly once (a second call
    changes nothing and sends nothing). Audited as `quote.spam_released`.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteRequest
    """

    return sync_detailed(
        quote_id=quote_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    quote_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | QuoteRequest]:
    """The spam filter was wrong - put this enquiry in the queue.

     Staff only, `quotes.manage`. Clears `spam` on an enquiry the filter held (owner, 2026-10-11) and
    sends what it never got: the office copy and the sender's confirmation, exactly once (a second call
    changes nothing and sends nothing). Audited as `quote.spam_released`.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteRequest]
    """

    kwargs = _get_kwargs(
        quote_id=quote_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    quote_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | QuoteRequest | None:
    """The spam filter was wrong - put this enquiry in the queue.

     Staff only, `quotes.manage`. Clears `spam` on an enquiry the filter held (owner, 2026-10-11) and
    sends what it never got: the office copy and the sender's confirmation, exactly once (a second call
    changes nothing and sends nothing). Audited as `quote.spam_released`.

    Args:
        quote_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
        )
    ).parsed
