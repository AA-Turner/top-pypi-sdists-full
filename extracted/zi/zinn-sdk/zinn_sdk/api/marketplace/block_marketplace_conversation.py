from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_conversation_block import MarketplaceConversationBlock
from ...types import UNSET, Response, Unset


def _get_kwargs(
    conversation_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/conversations/{conversation_id}/block".format(
            conversation_id=quote(str(conversation_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceConversationBlock | None:
    if response.status_code == 200:
        response_200 = MarketplaceConversationBlock.from_dict(response.json())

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
) -> Response[Error | MarketplaceConversationBlock]:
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
) -> Response[Error | MarketplaceConversationBlock]:
    """Block the other side of this thread.

     Stops new messages both ways in every thread between the two organizations, order threads included.
    An order itself goes on, and our staff can still write. Blocking twice is the same as once. The
    other side is not told who closed the conversation.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceConversationBlock]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
        org_id=org_id,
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
) -> Error | MarketplaceConversationBlock | None:
    """Block the other side of this thread.

     Stops new messages both ways in every thread between the two organizations, order threads included.
    An order itself goes on, and our staff can still write. Blocking twice is the same as once. The
    other side is not told who closed the conversation.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceConversationBlock
    """

    return sync_detailed(
        conversation_id=conversation_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceConversationBlock]:
    """Block the other side of this thread.

     Stops new messages both ways in every thread between the two organizations, order threads included.
    An order itself goes on, and our staff can still write. Blocking twice is the same as once. The
    other side is not told who closed the conversation.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceConversationBlock]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | MarketplaceConversationBlock | None:
    """Block the other side of this thread.

     Stops new messages both ways in every thread between the two organizations, order threads included.
    An order itself goes on, and our staff can still write. Blocking twice is the same as once. The
    other side is not told who closed the conversation.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceConversationBlock
    """

    return (
        await asyncio_detailed(
            conversation_id=conversation_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
