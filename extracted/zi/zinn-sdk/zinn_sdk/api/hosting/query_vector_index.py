from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vector_query_request import VectorQueryRequest
from ...models.vector_query_result import VectorQueryResult
from ...types import Response


def _get_kwargs(
    index_id: UUID,
    *,
    body: VectorQueryRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/vector/indexes/{index_id}/query".format(
            index_id=quote(str(index_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VectorQueryResult | None:
    if response.status_code == 200:
        response_200 = VectorQueryResult.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VectorQueryResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    index_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VectorQueryRequest,
) -> Response[Error | VectorQueryResult]:
    """Find the nearest vectors.

     Returns the `top_k` nearest vectors, nearest first, optionally restricted to those whose metadata
    contains `filter`. `distance` is in the index's own metric, so smaller is always nearer whichever
    metric you chose.

    ⛔ A query **spends the plan's monthly query allowance**, which is why it requires `vector.manage`
    rather than `vector.view` — a read that costs money is not a read.

    Args:
        index_id (UUID):
        body (VectorQueryRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VectorQueryResult]
    """

    kwargs = _get_kwargs(
        index_id=index_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    index_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VectorQueryRequest,
) -> Error | VectorQueryResult | None:
    """Find the nearest vectors.

     Returns the `top_k` nearest vectors, nearest first, optionally restricted to those whose metadata
    contains `filter`. `distance` is in the index's own metric, so smaller is always nearer whichever
    metric you chose.

    ⛔ A query **spends the plan's monthly query allowance**, which is why it requires `vector.manage`
    rather than `vector.view` — a read that costs money is not a read.

    Args:
        index_id (UUID):
        body (VectorQueryRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VectorQueryResult
    """

    return sync_detailed(
        index_id=index_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    index_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VectorQueryRequest,
) -> Response[Error | VectorQueryResult]:
    """Find the nearest vectors.

     Returns the `top_k` nearest vectors, nearest first, optionally restricted to those whose metadata
    contains `filter`. `distance` is in the index's own metric, so smaller is always nearer whichever
    metric you chose.

    ⛔ A query **spends the plan's monthly query allowance**, which is why it requires `vector.manage`
    rather than `vector.view` — a read that costs money is not a read.

    Args:
        index_id (UUID):
        body (VectorQueryRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VectorQueryResult]
    """

    kwargs = _get_kwargs(
        index_id=index_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    index_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VectorQueryRequest,
) -> Error | VectorQueryResult | None:
    """Find the nearest vectors.

     Returns the `top_k` nearest vectors, nearest first, optionally restricted to those whose metadata
    contains `filter`. `distance` is in the index's own metric, so smaller is always nearer whichever
    metric you chose.

    ⛔ A query **spends the plan's monthly query allowance**, which is why it requires `vector.manage`
    rather than `vector.view` — a read that costs money is not a read.

    Args:
        index_id (UUID):
        body (VectorQueryRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VectorQueryResult
    """

    return (
        await asyncio_detailed(
            index_id=index_id,
            client=client,
            body=body,
        )
    ).parsed
