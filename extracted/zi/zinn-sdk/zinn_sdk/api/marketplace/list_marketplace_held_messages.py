from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_marketplace_held_messages_response_200 import ListMarketplaceHeldMessagesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/held-messages",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListMarketplaceHeldMessagesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListMarketplaceHeldMessagesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListMarketplaceHeldMessagesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListMarketplaceHeldMessagesResponse200]:
    """Messages the contact policy is holding for staff review.

     docs/133 D26. The `hold` rung is the top of the ladder on pre-sales, and it holds a message pending
    a human decision. Without this queue that rung swallowed the message: the buyer never learned it was
    undelivered, the seller never saw it, and nothing could release it.

    The **original** body is returned, not the masked copy — a reviewer deciding whether we were wrong
    has to see what the sender actually typed, which is why the body is immutable at the database rather
    than by convention.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceHeldMessagesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListMarketplaceHeldMessagesResponse200 | None:
    """Messages the contact policy is holding for staff review.

     docs/133 D26. The `hold` rung is the top of the ladder on pre-sales, and it holds a message pending
    a human decision. Without this queue that rung swallowed the message: the buyer never learned it was
    undelivered, the seller never saw it, and nothing could release it.

    The **original** body is returned, not the masked copy — a reviewer deciding whether we were wrong
    has to see what the sender actually typed, which is why the body is immutable at the database rather
    than by convention.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceHeldMessagesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListMarketplaceHeldMessagesResponse200]:
    """Messages the contact policy is holding for staff review.

     docs/133 D26. The `hold` rung is the top of the ladder on pre-sales, and it holds a message pending
    a human decision. Without this queue that rung swallowed the message: the buyer never learned it was
    undelivered, the seller never saw it, and nothing could release it.

    The **original** body is returned, not the masked copy — a reviewer deciding whether we were wrong
    has to see what the sender actually typed, which is why the body is immutable at the database rather
    than by convention.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceHeldMessagesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListMarketplaceHeldMessagesResponse200 | None:
    """Messages the contact policy is holding for staff review.

     docs/133 D26. The `hold` rung is the top of the ladder on pre-sales, and it holds a message pending
    a human decision. Without this queue that rung swallowed the message: the buyer never learned it was
    undelivered, the seller never saw it, and nothing could release it.

    The **original** body is returned, not the masked copy — a reviewer deciding whether we were wrong
    has to see what the sender actually typed, which is why the body is immutable at the database rather
    than by convention.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceHeldMessagesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
