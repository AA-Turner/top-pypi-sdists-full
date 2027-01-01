from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.not_found import NotFound
from ...models.payload_too_large import PayloadTooLarge
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...models.unsupported_media_type import UnsupportedMediaType
from ...types import UNSET, Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/profile/image",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Any
    | Forbidden
    | NotFound
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 413:
        response_413 = PayloadTooLarge.from_dict(response.json())

        return response_413

    if response.status_code == 415:
        response_415 = UnsupportedMediaType.from_dict(response.json())

        return response_415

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
    Any | Forbidden | NotFound | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType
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
) -> Response[
    Any | Forbidden | NotFound | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType
]:
    """Sets the signed-in person's picture.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | NotFound | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> (
    Any
    | Forbidden
    | NotFound
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    """Sets the signed-in person's picture.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | NotFound | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    Any | Forbidden | NotFound | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType
]:
    """Sets the signed-in person's picture.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | NotFound | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> (
    Any
    | Forbidden
    | NotFound
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    """Sets the signed-in person's picture.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | NotFound | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
