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
    conversation_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["locale"] = locale

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/conversations/{conversation_id}/messages".format(
            conversation_id=quote(str(conversation_id), safe=""),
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
) -> Response[Error | MarketplaceMessageList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceMessageList]:
    """One thread's messages, for whichever side of it you are on.

     docs/147 §5. The door both parties share — above all the SELLER's way to read a pre-sales question,
    which the buyer-keyed enquiry route cannot serve. Reading clears your side's unread count. Held
    messages are hidden from both parties.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):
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
        conversation_id=conversation_id,
        org_id=org_id,
        locale=locale,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceMessageList | None:
    """One thread's messages, for whichever side of it you are on.

     docs/147 §5. The door both parties share — above all the SELLER's way to read a pre-sales question,
    which the buyer-keyed enquiry route cannot serve. Reading clears your side's unread count. Held
    messages are hidden from both parties.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):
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
        conversation_id=conversation_id,
        client=client,
        org_id=org_id,
        locale=locale,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceMessageList]:
    """One thread's messages, for whichever side of it you are on.

     docs/147 §5. The door both parties share — above all the SELLER's way to read a pre-sales question,
    which the buyer-keyed enquiry route cannot serve. Reading clears your side's unread count. Held
    messages are hidden from both parties.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):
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
        conversation_id=conversation_id,
        org_id=org_id,
        locale=locale,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceMessageList | None:
    """One thread's messages, for whichever side of it you are on.

     docs/147 §5. The door both parties share — above all the SELLER's way to read a pre-sales question,
    which the buyer-keyed enquiry route cannot serve. Reading clears your side's unread count. Held
    messages are hidden from both parties.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):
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
            conversation_id=conversation_id,
            client=client,
            org_id=org_id,
            locale=locale,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
