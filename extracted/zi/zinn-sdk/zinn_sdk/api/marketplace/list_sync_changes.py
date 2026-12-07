from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_sync_changes_project import ListSyncChangesProject
from ...models.list_sync_changes_response_200 import ListSyncChangesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    project: ListSyncChangesProject,
    since: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    params["since"] = since

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/listing-sync/changes",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ListSyncChangesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSyncChangesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ListSyncChangesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: ListSyncChangesProject,
    since: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | ListSyncChangesResponse200]:
    """The partner marketplace pulls V2's own websites/businesses-for-sale changes since a cursor.

     **Unauthenticated by design**, signed like `upsertSyncedListing` with an empty Idempotency-Key and
    empty body. Returns V2-origin listing documents and tombstones in `sync_seq` order, at most 200 a
    page; page with `next_cursor` while `has_more`.

    Args:
        project (ListSyncChangesProject):
        since (str | Unset):
        limit (int | Unset):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ListSyncChangesResponse200]
    """

    kwargs = _get_kwargs(
        project=project,
        since=since,
        limit=limit,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    project: ListSyncChangesProject,
    since: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | ListSyncChangesResponse200 | None:
    """The partner marketplace pulls V2's own websites/businesses-for-sale changes since a cursor.

     **Unauthenticated by design**, signed like `upsertSyncedListing` with an empty Idempotency-Key and
    empty body. Returns V2-origin listing documents and tombstones in `sync_seq` order, at most 200 a
    page; page with `next_cursor` while `has_more`.

    Args:
        project (ListSyncChangesProject):
        since (str | Unset):
        limit (int | Unset):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ListSyncChangesResponse200
    """

    return sync_detailed(
        client=client,
        project=project,
        since=since,
        limit=limit,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: ListSyncChangesProject,
    since: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | ListSyncChangesResponse200]:
    """The partner marketplace pulls V2's own websites/businesses-for-sale changes since a cursor.

     **Unauthenticated by design**, signed like `upsertSyncedListing` with an empty Idempotency-Key and
    empty body. Returns V2-origin listing documents and tombstones in `sync_seq` order, at most 200 a
    page; page with `next_cursor` while `has_more`.

    Args:
        project (ListSyncChangesProject):
        since (str | Unset):
        limit (int | Unset):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ListSyncChangesResponse200]
    """

    kwargs = _get_kwargs(
        project=project,
        since=since,
        limit=limit,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    project: ListSyncChangesProject,
    since: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | ListSyncChangesResponse200 | None:
    """The partner marketplace pulls V2's own websites/businesses-for-sale changes since a cursor.

     **Unauthenticated by design**, signed like `upsertSyncedListing` with an empty Idempotency-Key and
    empty body. Returns V2-origin listing documents and tombstones in `sync_seq` order, at most 200 a
    page; page with `next_cursor` while `has_more`.

    Args:
        project (ListSyncChangesProject):
        since (str | Unset):
        limit (int | Unset):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ListSyncChangesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            project=project,
            since=since,
            limit=limit,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
