from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_publish_result import StatusPublishResult
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/status/publish",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StatusPublishResult | None:
    if response.status_code == 200:
        response_200 = StatusPublishResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StatusPublishResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StatusPublishResult]:
    """Re-publish the public status board (staff).

     The repair path: when a publish fails the incident is saved and the page is stale, and this retries
    without re-editing anything.

    Idempotent — publishing always sends the whole current set rather than a delta, so a retry, a
    duplicate delivery and a first attempt all converge on the same board.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPublishResult]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StatusPublishResult | None:
    """Re-publish the public status board (staff).

     The repair path: when a publish fails the incident is saved and the page is stale, and this retries
    without re-editing anything.

    Idempotent — publishing always sends the whole current set rather than a delta, so a retry, a
    duplicate delivery and a first attempt all converge on the same board.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPublishResult
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StatusPublishResult]:
    """Re-publish the public status board (staff).

     The repair path: when a publish fails the incident is saved and the page is stale, and this retries
    without re-editing anything.

    Idempotent — publishing always sends the whole current set rather than a delta, so a retry, a
    duplicate delivery and a first attempt all converge on the same board.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPublishResult]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StatusPublishResult | None:
    """Re-publish the public status board (staff).

     The repair path: when a publish fails the incident is saved and the page is stale, and this retries
    without re-editing anything.

    Idempotent — publishing always sends the whole current set rather than a delta, so a retry, a
    duplicate delivery and a first attempt all converge on the same board.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPublishResult
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
