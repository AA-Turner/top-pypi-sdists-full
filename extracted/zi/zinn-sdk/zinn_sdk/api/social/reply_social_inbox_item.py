from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reply_social_inbox_item_body import ReplySocialInboxItemBody
from ...models.social_inbox_item import SocialInboxItem
from ...types import Response


def _get_kwargs(
    item_id: UUID,
    *,
    body: ReplySocialInboxItemBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/inbox/{item_id}/reply".format(
            item_id=quote(str(item_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialInboxItem | None:
    if response.status_code == 200:
        response_200 = SocialInboxItem.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialInboxItem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReplySocialInboxItemBody,
) -> Response[Error | SocialInboxItem]:
    """Answer one inbox item as the connected account (a reply to a direct message stays direct), then mark
    it done.

     Refused with 422 `PLAN_LIMIT` (`refusal.social.inboxNeedsPro`) when the plan does not include the
    unified inbox.

    Args:
        item_id (UUID):
        body (ReplySocialInboxItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialInboxItem]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReplySocialInboxItemBody,
) -> Error | SocialInboxItem | None:
    """Answer one inbox item as the connected account (a reply to a direct message stays direct), then mark
    it done.

     Refused with 422 `PLAN_LIMIT` (`refusal.social.inboxNeedsPro`) when the plan does not include the
    unified inbox.

    Args:
        item_id (UUID):
        body (ReplySocialInboxItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialInboxItem
    """

    return sync_detailed(
        item_id=item_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReplySocialInboxItemBody,
) -> Response[Error | SocialInboxItem]:
    """Answer one inbox item as the connected account (a reply to a direct message stays direct), then mark
    it done.

     Refused with 422 `PLAN_LIMIT` (`refusal.social.inboxNeedsPro`) when the plan does not include the
    unified inbox.

    Args:
        item_id (UUID):
        body (ReplySocialInboxItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialInboxItem]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReplySocialInboxItemBody,
) -> Error | SocialInboxItem | None:
    """Answer one inbox item as the connected account (a reply to a direct message stays direct), then mark
    it done.

     Refused with 422 `PLAN_LIMIT` (`refusal.social.inboxNeedsPro`) when the plan does not include the
    unified inbox.

    Args:
        item_id (UUID):
        body (ReplySocialInboxItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialInboxItem
    """

    return (
        await asyncio_detailed(
            item_id=item_id,
            client=client,
            body=body,
        )
    ).parsed
