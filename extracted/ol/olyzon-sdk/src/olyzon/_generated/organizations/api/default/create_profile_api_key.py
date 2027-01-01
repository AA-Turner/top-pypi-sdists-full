from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.created_api_key import CreatedApiKey
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.new_profile_api_key import NewProfileApiKey
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: NewProfileApiKey,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/profile/api-keys",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Conflict
    | CreatedApiKey
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 201:
        response_201 = CreatedApiKey.from_dict(response.json())

        return response_201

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

    if response.status_code == 409:
        response_409 = Conflict.from_dict(response.json())

        return response_409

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
    Conflict | CreatedApiKey | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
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
    body: NewProfileApiKey,
) -> Response[
    Conflict | CreatedApiKey | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Creates an API key of the signed-in person, answered with its secret,
    once (`Cache-Control: no-store`). Its name is its own among the person's
    keys (`409 name_taken`). Only a person creates one, signed in
    on the web or in a first-party app (the CLI, desktop, mobile): never an
    API key's session nor a third-party client's. From an app, the key's
    scopes are within what the person granted it, and default to them.

    Args:
        body (NewProfileApiKey): A person's API key to create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | CreatedApiKey | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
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
    body: NewProfileApiKey,
) -> (
    Conflict
    | CreatedApiKey
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    """Creates an API key of the signed-in person, answered with its secret,
    once (`Cache-Control: no-store`). Its name is its own among the person's
    keys (`409 name_taken`). Only a person creates one, signed in
    on the web or in a first-party app (the CLI, desktop, mobile): never an
    API key's session nor a third-party client's. From an app, the key's
    scopes are within what the person granted it, and default to them.

    Args:
        body (NewProfileApiKey): A person's API key to create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | CreatedApiKey | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: NewProfileApiKey,
) -> Response[
    Conflict | CreatedApiKey | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Creates an API key of the signed-in person, answered with its secret,
    once (`Cache-Control: no-store`). Its name is its own among the person's
    keys (`409 name_taken`). Only a person creates one, signed in
    on the web or in a first-party app (the CLI, desktop, mobile): never an
    API key's session nor a third-party client's. From an app, the key's
    scopes are within what the person granted it, and default to them.

    Args:
        body (NewProfileApiKey): A person's API key to create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | CreatedApiKey | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: NewProfileApiKey,
) -> (
    Conflict
    | CreatedApiKey
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    """Creates an API key of the signed-in person, answered with its secret,
    once (`Cache-Control: no-store`). Its name is its own among the person's
    keys (`409 name_taken`). Only a person creates one, signed in
    on the web or in a first-party app (the CLI, desktop, mobile): never an
    API key's session nor a third-party client's. From an app, the key's
    scopes are within what the person granted it, and default to them.

    Args:
        body (NewProfileApiKey): A person's API key to create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | CreatedApiKey | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
