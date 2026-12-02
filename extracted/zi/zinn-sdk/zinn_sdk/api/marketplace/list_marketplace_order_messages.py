from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_message_list import MarketplaceMessageList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sale_id: UUID,
    *,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/orders/{sale_id}/messages".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceMessageList | None:
    if response.status_code == 200:
        response_200 = MarketplaceMessageList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceMessageList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceMessageList]:
    """The order chat.

     docs/82 §4. A per-order conversation between buyer and seller, and staff on a dispute. Messages are
    part of the order record and are evidence in a dispute.

    A held message is excluded from **both** parties, not just the recipient: showing a sender their own
    held message as if it had been delivered is how someone concludes they are being ignored and leaves
    for email — the outcome the whole feature exists to avoid.

    Reading clears the caller's unread count.

    Args:
        sale_id (UUID):
        locale (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessageList]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        locale=locale,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceMessageList | None:
    """The order chat.

     docs/82 §4. A per-order conversation between buyer and seller, and staff on a dispute. Messages are
    part of the order record and are evidence in a dispute.

    A held message is excluded from **both** parties, not just the recipient: showing a sender their own
    held message as if it had been delivered is how someone concludes they are being ignored and leaves
    for email — the outcome the whole feature exists to avoid.

    Reading clears the caller's unread count.

    Args:
        sale_id (UUID):
        locale (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessageList
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
        locale=locale,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceMessageList]:
    """The order chat.

     docs/82 §4. A per-order conversation between buyer and seller, and staff on a dispute. Messages are
    part of the order record and are evidence in a dispute.

    A held message is excluded from **both** parties, not just the recipient: showing a sender their own
    held message as if it had been delivered is how someone concludes they are being ignored and leaves
    for email — the outcome the whole feature exists to avoid.

    Reading clears the caller's unread count.

    Args:
        sale_id (UUID):
        locale (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessageList]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        locale=locale,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceMessageList | None:
    """The order chat.

     docs/82 §4. A per-order conversation between buyer and seller, and staff on a dispute. Messages are
    part of the order record and are evidence in a dispute.

    A held message is excluded from **both** parties, not just the recipient: showing a sender their own
    held message as if it had been delivered is how someone concludes they are being ignored and leaves
    for email — the outcome the whole feature exists to avoid.

    Reading clears the caller's unread count.

    Args:
        sale_id (UUID):
        locale (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessageList
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            locale=locale,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
