from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.node_search_results import NodeSearchResults
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    *,
    q: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/graph/search",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = NodeSearchResults.from_dict(response.json())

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
) -> Response[
    Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str,
) -> Response[
    Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized
]:
    """The instances the caller sees whose name holds `q`, accents and case
    ignored: those that start with it first, each by name, at most 20 and no
    cursor (a search narrows by its words). Of every entity but projects;
    never their values nor their memories.

    Args:
        q (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str,
) -> Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized | None:
    """The instances the caller sees whose name holds `q`, accents and case
    ignored: those that start with it first, each by name, at most 20 and no
    cursor (a search narrows by its words). Of every entity but projects;
    never their values nor their memories.

    Args:
        q (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str,
) -> Response[
    Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized
]:
    """The instances the caller sees whose name holds `q`, accents and case
    ignored: those that start with it first, each by name, at most 20 and no
    cursor (a search narrows by its words). Of every entity but projects;
    never their values nor their memories.

    Args:
        q (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str,
) -> Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized | None:
    """The instances the caller sees whose name holds `q`, accents and case
    ignored: those that start with it first, each by name, at most 20 and no
    cursor (a search narrows by its words). Of every entity but projects;
    never their values nor their memories.

    Args:
        q (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NodeSearchResults | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
        )
    ).parsed
