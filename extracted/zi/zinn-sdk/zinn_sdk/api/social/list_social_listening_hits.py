import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_social_listening_hits_response_200 import ListSocialListeningHitsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    query_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_query_id: str | Unset = UNSET
    if not isinstance(query_id, Unset):
        json_query_id = str(query_id)
    params["queryId"] = json_query_id

    json_before: str | Unset = UNSET
    if not isinstance(before, Unset):
        json_before = before.isoformat()
    params["before"] = json_before

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/listening/hits",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSocialListeningHitsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSocialListeningHitsResponse200.from_dict(response.json())

        return response_200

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListSocialListeningHitsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    query_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> Response[Error | ListSocialListeningHitsResponse200]:
    """Public posts the workspace's searches found, newest first, 50 a page.

    Args:
        query_id (UUID | Unset):
        before (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSocialListeningHitsResponse200]
    """

    kwargs = _get_kwargs(
        query_id=query_id,
        before=before,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    query_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> Error | ListSocialListeningHitsResponse200 | None:
    """Public posts the workspace's searches found, newest first, 50 a page.

    Args:
        query_id (UUID | Unset):
        before (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSocialListeningHitsResponse200
    """

    return sync_detailed(
        client=client,
        query_id=query_id,
        before=before,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    query_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> Response[Error | ListSocialListeningHitsResponse200]:
    """Public posts the workspace's searches found, newest first, 50 a page.

    Args:
        query_id (UUID | Unset):
        before (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSocialListeningHitsResponse200]
    """

    kwargs = _get_kwargs(
        query_id=query_id,
        before=before,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    query_id: UUID | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
) -> Error | ListSocialListeningHitsResponse200 | None:
    """Public posts the workspace's searches found, newest first, 50 a page.

    Args:
        query_id (UUID | Unset):
        before (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSocialListeningHitsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            query_id=query_id,
            before=before,
        )
    ).parsed
