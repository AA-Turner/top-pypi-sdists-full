from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_rate import TimeRate
from ...types import Response


def _get_kwargs(
    rate_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/agency/time/rates/{rate_id}".format(
            rate_id=quote(str(rate_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeRate | None:
    if response.status_code == 200:
        response_200 = TimeRate.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | TimeRate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TimeRate]:
    """Archive a rate card.

     ⛔ Archives; never deletes. A rate card that priced an invoice is part of how that money was arrived
    at, and a deleted row makes an issued document unexplainable.

    Args:
        rate_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeRate]
    """

    kwargs = _get_kwargs(
        rate_id=rate_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | TimeRate | None:
    """Archive a rate card.

     ⛔ Archives; never deletes. A rate card that priced an invoice is part of how that money was arrived
    at, and a deleted row makes an issued document unexplainable.

    Args:
        rate_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeRate
    """

    return sync_detailed(
        rate_id=rate_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TimeRate]:
    """Archive a rate card.

     ⛔ Archives; never deletes. A rate card that priced an invoice is part of how that money was arrived
    at, and a deleted row makes an issued document unexplainable.

    Args:
        rate_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeRate]
    """

    kwargs = _get_kwargs(
        rate_id=rate_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | TimeRate | None:
    """Archive a rate card.

     ⛔ Archives; never deletes. A rate card that priced an invoice is part of how that money was arrived
    at, and a deleted row makes an issued document unexplainable.

    Args:
        rate_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeRate
    """

    return (
        await asyncio_detailed(
            rate_id=rate_id,
            client=client,
        )
    ).parsed
