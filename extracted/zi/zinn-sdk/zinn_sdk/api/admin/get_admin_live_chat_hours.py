from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_live_chat_hours import AdminLiveChatHours
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/live-chat/hours",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminLiveChatHours | Error | None:
    if response.status_code == 200:
        response_200 = AdminLiveChatHours.from_dict(response.json())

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
) -> Response[AdminLiveChatHours | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminLiveChatHours | Error]:
    """Our office hours for "Talk to a person" on our own chat.

     Staff only (`tickets.view`). Owner spec 2026-10-08: three modes — `off` ("Off all day", the DEFAULT:
    visitors are not offered a person), `on` ("On all day") and `scheduled` (per weekday + time zone,
    Europe/London unless changed). Outside them the launcher hides the option; the AI assistant and the
    ticket form stay.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLiveChatHours | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminLiveChatHours | Error | None:
    """Our office hours for "Talk to a person" on our own chat.

     Staff only (`tickets.view`). Owner spec 2026-10-08: three modes — `off` ("Off all day", the DEFAULT:
    visitors are not offered a person), `on` ("On all day") and `scheduled` (per weekday + time zone,
    Europe/London unless changed). Outside them the launcher hides the option; the AI assistant and the
    ticket form stay.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLiveChatHours | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminLiveChatHours | Error]:
    """Our office hours for "Talk to a person" on our own chat.

     Staff only (`tickets.view`). Owner spec 2026-10-08: three modes — `off` ("Off all day", the DEFAULT:
    visitors are not offered a person), `on` ("On all day") and `scheduled` (per weekday + time zone,
    Europe/London unless changed). Outside them the launcher hides the option; the AI assistant and the
    ticket form stay.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLiveChatHours | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminLiveChatHours | Error | None:
    """Our office hours for "Talk to a person" on our own chat.

     Staff only (`tickets.view`). Owner spec 2026-10-08: three modes — `off` ("Off all day", the DEFAULT:
    visitors are not offered a person), `on` ("On all day") and `scheduled` (per weekday + time zone,
    Europe/London unless changed). Outside them the launcher hides the option; the AI assistant and the
    ticket form stay.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLiveChatHours | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
