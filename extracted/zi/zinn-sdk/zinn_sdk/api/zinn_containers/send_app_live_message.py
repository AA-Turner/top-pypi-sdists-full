from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_live_message import ContainerLiveMessage
from ...models.container_live_sent import ContainerLiveSent
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ContainerLiveMessage,
    authorization: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Authorization"] = str(authorization)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/app-live/messages",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ContainerLiveSent | Error | None:
    if response.status_code == 202:
        response_202 = ContainerLiveSent.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 413:
        response_413 = cast(Any, None)
        return response_413

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = cast(Any, None)
        return response_429

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ContainerLiveSent | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerLiveMessage,
    authorization: str,
) -> Response[Any | ContainerLiveSent | Error]:
    """An app's own server tells every open page that something changed.

     Send `Authorization: Bearer <ZINN_LIVE_KEY>`; the key is in the app's environment and belongs to
    that one app. Everyone who can open the app receives the message, so never put anything private in
    it. A wrong or replaced key, or an app with live updates off, gets 404.

    Args:
        authorization (str):
        body (ContainerLiveMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ContainerLiveSent | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        authorization=authorization,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerLiveMessage,
    authorization: str,
) -> Any | ContainerLiveSent | Error | None:
    """An app's own server tells every open page that something changed.

     Send `Authorization: Bearer <ZINN_LIVE_KEY>`; the key is in the app's environment and belongs to
    that one app. Everyone who can open the app receives the message, so never put anything private in
    it. A wrong or replaced key, or an app with live updates off, gets 404.

    Args:
        authorization (str):
        body (ContainerLiveMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ContainerLiveSent | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        authorization=authorization,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerLiveMessage,
    authorization: str,
) -> Response[Any | ContainerLiveSent | Error]:
    """An app's own server tells every open page that something changed.

     Send `Authorization: Bearer <ZINN_LIVE_KEY>`; the key is in the app's environment and belongs to
    that one app. Everyone who can open the app receives the message, so never put anything private in
    it. A wrong or replaced key, or an app with live updates off, gets 404.

    Args:
        authorization (str):
        body (ContainerLiveMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ContainerLiveSent | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        authorization=authorization,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerLiveMessage,
    authorization: str,
) -> Any | ContainerLiveSent | Error | None:
    """An app's own server tells every open page that something changed.

     Send `Authorization: Bearer <ZINN_LIVE_KEY>`; the key is in the app's environment and belongs to
    that one app. Everyone who can open the app receives the message, so never put anything private in
    it. A wrong or replaced key, or an app with live updates off, gets 404.

    Args:
        authorization (str):
        body (ContainerLiveMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ContainerLiveSent | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            authorization=authorization,
        )
    ).parsed
