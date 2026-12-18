from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_listening_query import SocialListeningQuery
from ...models.social_listening_query_patch import SocialListeningQueryPatch
from ...types import Response


def _get_kwargs(
    query_id: UUID,
    *,
    body: SocialListeningQueryPatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/social/listening/queries/{query_id}".format(
            query_id=quote(str(query_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialListeningQuery | None:
    if response.status_code == 200:
        response_200 = SocialListeningQuery.from_dict(response.json())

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
) -> Response[Error | SocialListeningQuery]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    query_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialListeningQueryPatch,
) -> Response[Error | SocialListeningQuery]:
    """Rename, change the words (reads again from the newest posts), pause or resume one search.

    Args:
        query_id (UUID):
        body (SocialListeningQueryPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialListeningQuery]
    """

    kwargs = _get_kwargs(
        query_id=query_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    query_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialListeningQueryPatch,
) -> Error | SocialListeningQuery | None:
    """Rename, change the words (reads again from the newest posts), pause or resume one search.

    Args:
        query_id (UUID):
        body (SocialListeningQueryPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialListeningQuery
    """

    return sync_detailed(
        query_id=query_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    query_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialListeningQueryPatch,
) -> Response[Error | SocialListeningQuery]:
    """Rename, change the words (reads again from the newest posts), pause or resume one search.

    Args:
        query_id (UUID):
        body (SocialListeningQueryPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialListeningQuery]
    """

    kwargs = _get_kwargs(
        query_id=query_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    query_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialListeningQueryPatch,
) -> Error | SocialListeningQuery | None:
    """Rename, change the words (reads again from the newest posts), pause or resume one search.

    Args:
        query_id (UUID):
        body (SocialListeningQueryPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialListeningQuery
    """

    return (
        await asyncio_detailed(
            query_id=query_id,
            client=client,
            body=body,
        )
    ).parsed
