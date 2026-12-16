from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.threads_data_deletion_callback_body import ThreadsDataDeletionCallbackBody
from ...models.threads_data_deletion_callback_response_200 import ThreadsDataDeletionCallbackResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ThreadsDataDeletionCallbackBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/syndication/threads/delete",
    }

    _kwargs["data"] = body.to_dict()
    headers["Content-Type"] = "application/x-www-form-urlencoded"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ThreadsDataDeletionCallbackResponse200 | None:
    if response.status_code == 200:
        response_200 = ThreadsDataDeletionCallbackResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ThreadsDataDeletionCallbackResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ThreadsDataDeletionCallbackBody,
) -> Response[Any | ThreadsDataDeletionCallbackResponse200]:
    """Meta's Threads data-deletion callback.

     ⛔ **No session**: server to server from Meta, verified exactly as `threadsUninstallCallback`. The
    person's Threads connections and tokens are deleted before the answer (we keep no other Threads
    data), then `url` (the status page, `threadsDeletionStatus`) and `confirmation_code` are returned as
    Meta requires.

    Args:
        body (ThreadsDataDeletionCallbackBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ThreadsDataDeletionCallbackResponse200]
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
    body: ThreadsDataDeletionCallbackBody,
) -> Any | ThreadsDataDeletionCallbackResponse200 | None:
    """Meta's Threads data-deletion callback.

     ⛔ **No session**: server to server from Meta, verified exactly as `threadsUninstallCallback`. The
    person's Threads connections and tokens are deleted before the answer (we keep no other Threads
    data), then `url` (the status page, `threadsDeletionStatus`) and `confirmation_code` are returned as
    Meta requires.

    Args:
        body (ThreadsDataDeletionCallbackBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ThreadsDataDeletionCallbackResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ThreadsDataDeletionCallbackBody,
) -> Response[Any | ThreadsDataDeletionCallbackResponse200]:
    """Meta's Threads data-deletion callback.

     ⛔ **No session**: server to server from Meta, verified exactly as `threadsUninstallCallback`. The
    person's Threads connections and tokens are deleted before the answer (we keep no other Threads
    data), then `url` (the status page, `threadsDeletionStatus`) and `confirmation_code` are returned as
    Meta requires.

    Args:
        body (ThreadsDataDeletionCallbackBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ThreadsDataDeletionCallbackResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ThreadsDataDeletionCallbackBody,
) -> Any | ThreadsDataDeletionCallbackResponse200 | None:
    """Meta's Threads data-deletion callback.

     ⛔ **No session**: server to server from Meta, verified exactly as `threadsUninstallCallback`. The
    person's Threads connections and tokens are deleted before the answer (we keep no other Threads
    data), then `url` (the status page, `threadsDeletionStatus`) and `confirmation_code` are returned as
    Meta requires.

    Args:
        body (ThreadsDataDeletionCallbackBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ThreadsDataDeletionCallbackResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
