from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_error_envelope import PlatformErrorEnvelope
from ...types import Response


def _get_kwargs(
    error_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform-errors/{error_id}".format(
            error_id=quote(str(error_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformErrorEnvelope | None:
    if response.status_code == 200:
        response_200 = PlatformErrorEnvelope.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PlatformErrorEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    error_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PlatformErrorEnvelope]:
    """One issue, with its traceback (staff).

     The same row as the list plus `stack`. The traceback is returned **only** here and never in the
    list, because it names our file paths and module layout and a list response is rendered in more
    places than a detail view is.

    Args:
        error_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformErrorEnvelope]
    """

    kwargs = _get_kwargs(
        error_id=error_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    error_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PlatformErrorEnvelope | None:
    """One issue, with its traceback (staff).

     The same row as the list plus `stack`. The traceback is returned **only** here and never in the
    list, because it names our file paths and module layout and a list response is rendered in more
    places than a detail view is.

    Args:
        error_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformErrorEnvelope
    """

    return sync_detailed(
        error_id=error_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    error_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PlatformErrorEnvelope]:
    """One issue, with its traceback (staff).

     The same row as the list plus `stack`. The traceback is returned **only** here and never in the
    list, because it names our file paths and module layout and a list response is rendered in more
    places than a detail view is.

    Args:
        error_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformErrorEnvelope]
    """

    kwargs = _get_kwargs(
        error_id=error_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    error_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PlatformErrorEnvelope | None:
    """One issue, with its traceback (staff).

     The same row as the list plus `stack`. The traceback is returned **only** here and never in the
    list, because it names our file paths and module layout and a list response is rendered in more
    places than a detail view is.

    Args:
        error_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformErrorEnvelope
    """

    return (
        await asyncio_detailed(
            error_id=error_id,
            client=client,
        )
    ).parsed
