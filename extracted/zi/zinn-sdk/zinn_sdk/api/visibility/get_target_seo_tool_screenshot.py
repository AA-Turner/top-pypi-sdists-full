from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    run_id: UUID,
    *,
    phrase: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["phrase"] = phrase

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/seo-tools/runs/{run_id}/screenshot".format(
            target_id=quote(str(target_id), safe=""),
            run_id=quote(str(run_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient,
    phrase: int | Unset = 0,
) -> Response[Error]:
    """The picture of a results page a snapshot run on this domain took (PNG).

     Served through Zinn®, never linked to the provider. `404` when the run is not a snapshot, the phrase
    has no picture, or the picture is no longer available — take a new snapshot. Reading costs nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        run_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        run_id=run_id,
        phrase=phrase,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient,
    phrase: int | Unset = 0,
) -> Error | None:
    """The picture of a results page a snapshot run on this domain took (PNG).

     Served through Zinn®, never linked to the provider. `404` when the run is not a snapshot, the phrase
    has no picture, or the picture is no longer available — take a new snapshot. Reading costs nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        run_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        target_id=target_id,
        run_id=run_id,
        client=client,
        phrase=phrase,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient,
    phrase: int | Unset = 0,
) -> Response[Error]:
    """The picture of a results page a snapshot run on this domain took (PNG).

     Served through Zinn®, never linked to the provider. `404` when the run is not a snapshot, the phrase
    has no picture, or the picture is no longer available — take a new snapshot. Reading costs nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        run_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        run_id=run_id,
        phrase=phrase,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient,
    phrase: int | Unset = 0,
) -> Error | None:
    """The picture of a results page a snapshot run on this domain took (PNG).

     Served through Zinn®, never linked to the provider. `404` when the run is not a snapshot, the phrase
    has no picture, or the picture is no longer available — take a new snapshot. Reading costs nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        run_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            run_id=run_id,
            client=client,
            phrase=phrase,
        )
    ).parsed
