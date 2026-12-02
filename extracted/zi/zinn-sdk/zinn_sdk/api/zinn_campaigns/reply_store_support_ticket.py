from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reply_store_support_ticket_body import ReplyStoreSupportTicketBody
from ...models.store_support_ticket import StoreSupportTicket
from ...types import Response


def _get_kwargs(
    reference: str,
    *,
    body: ReplyStoreSupportTicketBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/support/tickets/{reference}/replies".format(
            reference=quote(str(reference), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoreSupportTicket | None:
    if response.status_code == 201:
        response_201 = StoreSupportTicket.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StoreSupportTicket]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    reference: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReplyStoreSupportTicketBody,
) -> Response[Error | StoreSupportTicket]:
    """The store owner replies to one of this store's tickets from the plugin.

     Store token only. Another store's ticket is a 404. The ticket returns to `open` (waiting on
    support); a closed ticket is a 422 with code `TICKET_CLOSED`.

    Args:
        reference (str):
        body (ReplyStoreSupportTicketBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreSupportTicket]
    """

    kwargs = _get_kwargs(
        reference=reference,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    reference: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReplyStoreSupportTicketBody,
) -> Error | StoreSupportTicket | None:
    """The store owner replies to one of this store's tickets from the plugin.

     Store token only. Another store's ticket is a 404. The ticket returns to `open` (waiting on
    support); a closed ticket is a 422 with code `TICKET_CLOSED`.

    Args:
        reference (str):
        body (ReplyStoreSupportTicketBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreSupportTicket
    """

    return sync_detailed(
        reference=reference,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    reference: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReplyStoreSupportTicketBody,
) -> Response[Error | StoreSupportTicket]:
    """The store owner replies to one of this store's tickets from the plugin.

     Store token only. Another store's ticket is a 404. The ticket returns to `open` (waiting on
    support); a closed ticket is a 422 with code `TICKET_CLOSED`.

    Args:
        reference (str):
        body (ReplyStoreSupportTicketBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreSupportTicket]
    """

    kwargs = _get_kwargs(
        reference=reference,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    reference: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReplyStoreSupportTicketBody,
) -> Error | StoreSupportTicket | None:
    """The store owner replies to one of this store's tickets from the plugin.

     Store token only. Another store's ticket is a 404. The ticket returns to `open` (waiting on
    support); a closed ticket is a 422 with code `TICKET_CLOSED`.

    Args:
        reference (str):
        body (ReplyStoreSupportTicketBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreSupportTicket
    """

    return (
        await asyncio_detailed(
            reference=reference,
            client=client,
            body=body,
        )
    ).parsed
