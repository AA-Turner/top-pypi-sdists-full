from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_support_ticket_list import StoreSupportTicketList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    before: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["before"] = before

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/store-connect/support/tickets",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoreSupportTicketList | None:
    if response.status_code == 200:
        response_200 = StoreSupportTicketList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StoreSupportTicketList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    before: str | Unset = UNSET,
) -> Response[Error | StoreSupportTicketList]:
    """This store's support tickets, newest first, with status and support's latest reply.

     Store token only. Never another store's ticket, even in the same organisation. A page of 50, never a
    cap: pass `before` = the last `reference` (`next_before`) for older ones. `answered` counts the
    tickets waiting on the store (the plugin's menu badge).

    Args:
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreSupportTicketList]
    """

    kwargs = _get_kwargs(
        before=before,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    before: str | Unset = UNSET,
) -> Error | StoreSupportTicketList | None:
    """This store's support tickets, newest first, with status and support's latest reply.

     Store token only. Never another store's ticket, even in the same organisation. A page of 50, never a
    cap: pass `before` = the last `reference` (`next_before`) for older ones. `answered` counts the
    tickets waiting on the store (the plugin's menu badge).

    Args:
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreSupportTicketList
    """

    return sync_detailed(
        client=client,
        before=before,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    before: str | Unset = UNSET,
) -> Response[Error | StoreSupportTicketList]:
    """This store's support tickets, newest first, with status and support's latest reply.

     Store token only. Never another store's ticket, even in the same organisation. A page of 50, never a
    cap: pass `before` = the last `reference` (`next_before`) for older ones. `answered` counts the
    tickets waiting on the store (the plugin's menu badge).

    Args:
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreSupportTicketList]
    """

    kwargs = _get_kwargs(
        before=before,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    before: str | Unset = UNSET,
) -> Error | StoreSupportTicketList | None:
    """This store's support tickets, newest first, with status and support's latest reply.

     Store token only. Never another store's ticket, even in the same organisation. A page of 50, never a
    cap: pass `before` = the last `reference` (`next_before`) for older ones. `answered` counts the
    tickets waiting on the store (the plugin's menu badge).

    Args:
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreSupportTicketList
    """

    return (
        await asyncio_detailed(
            client=client,
            before=before,
        )
    ).parsed
