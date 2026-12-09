from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_agent_analytics import ChatAgentAnalytics
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/chat-agent/analytics".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ChatAgentAnalytics | Error | None:
    if response.status_code == 200:
        response_200 = ChatAgentAnalytics.from_dict(response.json())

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
) -> Response[ChatAgentAnalytics | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[ChatAgentAnalytics | Error]:
    """Questions, answered, declined and leads per day.

     One row per UTC day, oldest first, every day present. Dashboard previews are not counted: they are
    the owner testing, not customers asking.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatAgentAnalytics | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> ChatAgentAnalytics | Error | None:
    """Questions, answered, declined and leads per day.

     One row per UTC day, oldest first, every day present. Dashboard previews are not counted: they are
    the owner testing, not customers asking.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatAgentAnalytics | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[ChatAgentAnalytics | Error]:
    """Questions, answered, declined and leads per day.

     One row per UTC day, oldest first, every day present. Dashboard previews are not counted: they are
    the owner testing, not customers asking.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatAgentAnalytics | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> ChatAgentAnalytics | Error | None:
    """Questions, answered, declined and leads per day.

     One row per UTC day, oldest first, every day present. Dashboard previews are not counted: they are
    the owner testing, not customers asking.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatAgentAnalytics | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            days=days,
        )
    ).parsed
