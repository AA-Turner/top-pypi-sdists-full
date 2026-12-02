from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    widget_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/chat/widgets/{widget_id}".format(
            widget_id=quote(str(widget_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Delete a chat, with its conversations and canned replies.

     Requires `livechat.manage`. Removes the widget and everything stored under it (its conversations,
    their transcripts and the canned replies scoped to it); the embed key stops answering at once. On a
    WordPress site we host, the managed install is re-applied so the widget leaves the site's pages.
    Another organisation's chat is `404`. Our own sites' chat cannot be deleted (`422`). Audit-logged as
    `livechat.widget.deleted`.

    Args:
        widget_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Delete a chat, with its conversations and canned replies.

     Requires `livechat.manage`. Removes the widget and everything stored under it (its conversations,
    their transcripts and the canned replies scoped to it); the embed key stops answering at once. On a
    WordPress site we host, the managed install is re-applied so the widget leaves the site's pages.
    Another organisation's chat is `404`. Our own sites' chat cannot be deleted (`422`). Audit-logged as
    `livechat.widget.deleted`.

    Args:
        widget_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        widget_id=widget_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Delete a chat, with its conversations and canned replies.

     Requires `livechat.manage`. Removes the widget and everything stored under it (its conversations,
    their transcripts and the canned replies scoped to it); the embed key stops answering at once. On a
    WordPress site we host, the managed install is re-applied so the widget leaves the site's pages.
    Another organisation's chat is `404`. Our own sites' chat cannot be deleted (`422`). Audit-logged as
    `livechat.widget.deleted`.

    Args:
        widget_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Delete a chat, with its conversations and canned replies.

     Requires `livechat.manage`. Removes the widget and everything stored under it (its conversations,
    their transcripts and the canned replies scoped to it); the embed key stops answering at once. On a
    WordPress site we host, the managed install is re-applied so the widget leaves the site's pages.
    Another organisation's chat is `404`. Our own sites' chat cannot be deleted (`422`). Audit-logged as
    `livechat.widget.deleted`.

    Args:
        widget_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            widget_id=widget_id,
            client=client,
        )
    ).parsed
