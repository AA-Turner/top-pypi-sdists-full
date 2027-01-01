from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.relationship import Relationship
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    type_: str,
    relationship: Relationship,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/preferences/types/{type_}/{relationship}".format(
            type_=quote(str(type_), safe=""),
            relationship=quote(str(relationship), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    type_: str,
    relationship: Relationship,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Removes the person's setting for a type and relationship. Removing it again changes nothing.

    Args:
        type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
            service's registry name, then its ID in that service's catalog.
        relationship (Relationship): Why a person is in a notification's audience, strongest
            first: `owner`
            and `requester` are stated by the sender, `member` is everyone else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        type_=type_,
        relationship=relationship,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    type_: str,
    relationship: Relationship,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Removes the person's setting for a type and relationship. Removing it again changes nothing.

    Args:
        type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
            service's registry name, then its ID in that service's catalog.
        relationship (Relationship): Why a person is in a notification's audience, strongest
            first: `owner`
            and `requester` are stated by the sender, `member` is everyone else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        type_=type_,
        relationship=relationship,
        client=client,
    ).parsed


async def asyncio_detailed(
    type_: str,
    relationship: Relationship,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Removes the person's setting for a type and relationship. Removing it again changes nothing.

    Args:
        type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
            service's registry name, then its ID in that service's catalog.
        relationship (Relationship): Why a person is in a notification's audience, strongest
            first: `owner`
            and `requester` are stated by the sender, `member` is everyone else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        type_=type_,
        relationship=relationship,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    type_: str,
    relationship: Relationship,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Removes the person's setting for a type and relationship. Removing it again changes nothing.

    Args:
        type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
            service's registry name, then its ID in that service's catalog.
        relationship (Relationship): Why a person is in a notification's audience, strongest
            first: `owner`
            and `requester` are stated by the sender, `member` is everyone else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            type_=type_,
            relationship=relationship,
            client=client,
        )
    ).parsed
