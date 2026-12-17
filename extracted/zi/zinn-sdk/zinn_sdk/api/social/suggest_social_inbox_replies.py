from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_inbox_suggestions import SocialInboxSuggestions
from ...types import Response


def _get_kwargs(
    item_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/inbox/{item_id}/suggest".format(
            item_id=quote(str(item_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialInboxSuggestions | None:
    if response.status_code == 200:
        response_200 = SocialInboxSuggestions.from_dict(response.json())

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
) -> Response[Error | SocialInboxSuggestions]:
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
) -> Response[Error | SocialInboxSuggestions]:
    """AI suggested replies to one inbox item, in the sender's language, plus its sentiment (stored on the
    item). Posts nothing.

     One model call through the Zinn® Social model router; it draws AI credits unless the workspace's own
    key runs it. Never fails for an unavailable model: `written` is false and `fallback_reason` says why
    (`not_in_good_standing`, `budget_exhausted`, `ai_unavailable`). Refused with 422 `PLAN_LIMIT`
    (`refusal.social.inboxNeedsPro`) when the plan does not include the unified inbox.

    Args:
        item_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialInboxSuggestions]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SocialInboxSuggestions | None:
    """AI suggested replies to one inbox item, in the sender's language, plus its sentiment (stored on the
    item). Posts nothing.

     One model call through the Zinn® Social model router; it draws AI credits unless the workspace's own
    key runs it. Never fails for an unavailable model: `written` is false and `fallback_reason` says why
    (`not_in_good_standing`, `budget_exhausted`, `ai_unavailable`). Refused with 422 `PLAN_LIMIT`
    (`refusal.social.inboxNeedsPro`) when the plan does not include the unified inbox.

    Args:
        item_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialInboxSuggestions
    """

    return sync_detailed(
        item_id=item_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SocialInboxSuggestions]:
    """AI suggested replies to one inbox item, in the sender's language, plus its sentiment (stored on the
    item). Posts nothing.

     One model call through the Zinn® Social model router; it draws AI credits unless the workspace's own
    key runs it. Never fails for an unavailable model: `written` is false and `fallback_reason` says why
    (`not_in_good_standing`, `budget_exhausted`, `ai_unavailable`). Refused with 422 `PLAN_LIMIT`
    (`refusal.social.inboxNeedsPro`) when the plan does not include the unified inbox.

    Args:
        item_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialInboxSuggestions]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SocialInboxSuggestions | None:
    """AI suggested replies to one inbox item, in the sender's language, plus its sentiment (stored on the
    item). Posts nothing.

     One model call through the Zinn® Social model router; it draws AI credits unless the workspace's own
    key runs it. Never fails for an unavailable model: `written` is false and `fallback_reason` says why
    (`not_in_good_standing`, `budget_exhausted`, `ai_unavailable`). Refused with 422 `PLAN_LIMIT`
    (`refusal.social.inboxNeedsPro`) when the plan does not include the unified inbox.

    Args:
        item_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialInboxSuggestions
    """

    return (
        await asyncio_detailed(
            item_id=item_id,
            client=client,
        )
    ).parsed
