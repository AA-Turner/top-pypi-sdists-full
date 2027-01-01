from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.integration_page import IntegrationPage
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    search: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["search"] = search

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/integrations/composio",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = IntegrationPage.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    search: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Lists the toolkits the agent can use, a page at a time, each saying
    whether the session's person has connected it. `limit` is at most 100,
    Composio's page; `cursor` is Composio's, passed through.

    Args:
        search (str | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        search=search,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    search: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Lists the toolkits the agent can use, a page at a time, each saying
    whether the session's person has connected it. `limit` is at most 100,
    Composio's page; `cursor` is Composio's, passed through.

    Args:
        search (str | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        search=search,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    search: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Lists the toolkits the agent can use, a page at a time, each saying
    whether the session's person has connected it. `limit` is at most 100,
    Composio's page; `cursor` is Composio's, passed through.

    Args:
        search (str | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        search=search,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    search: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Lists the toolkits the agent can use, a page at a time, each saying
    whether the session's person has connected it. `limit` is at most 100,
    Composio's page; `cursor` is Composio's, passed through.

    Args:
        search (str | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | IntegrationPage | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            search=search,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
