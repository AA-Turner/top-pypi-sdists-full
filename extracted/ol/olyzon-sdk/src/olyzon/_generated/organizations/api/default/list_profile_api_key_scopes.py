from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.not_found import NotFound
from ...models.scope_list import ScopeList
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/profile/api-keys/scopes",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | NotFound | ScopeList | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = ScopeList.from_dict(response.json())

        return response_200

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
) -> Response[Forbidden | NotFound | ScopeList | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Forbidden | NotFound | ScopeList | ServerError | Unauthorized]:
    """The scopes a person's API key may be given: the instance's services'
    levels, and the person scopes; in a first-party app, only those within
    what the person granted it. The key acts within what its person holds in
    each workspace, whatever it is given.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | NotFound | ScopeList | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Forbidden | NotFound | ScopeList | ServerError | Unauthorized | None:
    """The scopes a person's API key may be given: the instance's services'
    levels, and the person scopes; in a first-party app, only those within
    what the person granted it. The key acts within what its person holds in
    each workspace, whatever it is given.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | NotFound | ScopeList | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Forbidden | NotFound | ScopeList | ServerError | Unauthorized]:
    """The scopes a person's API key may be given: the instance's services'
    levels, and the person scopes; in a first-party app, only those within
    what the person granted it. The key acts within what its person holds in
    each workspace, whatever it is given.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | NotFound | ScopeList | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Forbidden | NotFound | ScopeList | ServerError | Unauthorized | None:
    """The scopes a person's API key may be given: the instance's services'
    levels, and the person scopes; in a first-party app, only those within
    what the person granted it. The key acts within what its person holds in
    each workspace, whatever it is given.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | NotFound | ScopeList | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
