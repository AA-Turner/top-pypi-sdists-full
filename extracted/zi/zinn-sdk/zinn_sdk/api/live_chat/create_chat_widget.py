from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_widget import ChatWidget
from ...models.chat_widget_create import ChatWidgetCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ChatWidgetCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/chat/widgets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ChatWidget | Error | None:
    if response.status_code == 201:
        response_201 = ChatWidget.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ChatWidget | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ChatWidgetCreate,
) -> Response[ChatWidget | Error]:
    """Create a chat for a site.

     Requires `livechat.manage`. The new widget is created **switched off**: a chat window that starts
    talking to a customer's visitors before they have asked for one is a consent problem, not a feature.
    For a site we host, leave `allowed_origins` out: the web address of the site is filled in. For any
    other site send it here; a chat with no address cannot be switched on.

    Args:
        body (ChatWidgetCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatWidget | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ChatWidgetCreate,
) -> ChatWidget | Error | None:
    """Create a chat for a site.

     Requires `livechat.manage`. The new widget is created **switched off**: a chat window that starts
    talking to a customer's visitors before they have asked for one is a consent problem, not a feature.
    For a site we host, leave `allowed_origins` out: the web address of the site is filled in. For any
    other site send it here; a chat with no address cannot be switched on.

    Args:
        body (ChatWidgetCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatWidget | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ChatWidgetCreate,
) -> Response[ChatWidget | Error]:
    """Create a chat for a site.

     Requires `livechat.manage`. The new widget is created **switched off**: a chat window that starts
    talking to a customer's visitors before they have asked for one is a consent problem, not a feature.
    For a site we host, leave `allowed_origins` out: the web address of the site is filled in. For any
    other site send it here; a chat with no address cannot be switched on.

    Args:
        body (ChatWidgetCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatWidget | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ChatWidgetCreate,
) -> ChatWidget | Error | None:
    """Create a chat for a site.

     Requires `livechat.manage`. The new widget is created **switched off**: a chat window that starts
    talking to a customer's visitors before they have asked for one is a consent problem, not a feature.
    For a site we host, leave `allowed_origins` out: the web address of the site is filled in. For any
    other site send it here; a chat with no address cannot be switched on.

    Args:
        body (ChatWidgetCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatWidget | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
