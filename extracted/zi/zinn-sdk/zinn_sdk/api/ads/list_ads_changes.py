from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_change_status import AdsChangeStatus
from ...models.error import Error
from ...models.list_ads_changes_response_200 import ListAdsChangesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    status: AdsChangeStatus | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    history: bool | Unset = UNSET,
    limit: int | Unset = 200,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_connection_id: str | Unset = UNSET
    if not isinstance(connection_id, Unset):
        json_connection_id = str(connection_id)
    params["connection_id"] = json_connection_id

    params["history"] = history

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/changes",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsChangesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsChangesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | ListAdsChangesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: AdsChangeStatus | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    history: bool | Unset = UNSET,
    limit: int | Unset = 200,
    cursor: str | Unset = UNSET,
) -> Response[Error | ListAdsChangesResponse200]:
    """The approve-first queue and the change history.

     Gated on `ads.view`. Newest first (`proposed_at`, then `id`), at most `limit` (default and maximum
    200) a page. `pending` changes wait for a person; `applied` ones carry `undoable` and `undo_until`
    (30 days). `page.next_cursor` follows on to the next page, so every change is reachable (the History
    tab pages with `history=true` and "Show more", ZAPOLISH1115). An unreadable `cursor` or a non-
    integer `limit` is a 422.

    Args:
        org_id (UUID | Unset):
        status (AdsChangeStatus | Unset):
        connection_id (UUID | Unset):
        history (bool | Unset):
        limit (int | Unset):  Default: 200.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsChangesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        connection_id=connection_id,
        history=history,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: AdsChangeStatus | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    history: bool | Unset = UNSET,
    limit: int | Unset = 200,
    cursor: str | Unset = UNSET,
) -> Error | ListAdsChangesResponse200 | None:
    """The approve-first queue and the change history.

     Gated on `ads.view`. Newest first (`proposed_at`, then `id`), at most `limit` (default and maximum
    200) a page. `pending` changes wait for a person; `applied` ones carry `undoable` and `undo_until`
    (30 days). `page.next_cursor` follows on to the next page, so every change is reachable (the History
    tab pages with `history=true` and "Show more", ZAPOLISH1115). An unreadable `cursor` or a non-
    integer `limit` is a 422.

    Args:
        org_id (UUID | Unset):
        status (AdsChangeStatus | Unset):
        connection_id (UUID | Unset):
        history (bool | Unset):
        limit (int | Unset):  Default: 200.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsChangesResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        status=status,
        connection_id=connection_id,
        history=history,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: AdsChangeStatus | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    history: bool | Unset = UNSET,
    limit: int | Unset = 200,
    cursor: str | Unset = UNSET,
) -> Response[Error | ListAdsChangesResponse200]:
    """The approve-first queue and the change history.

     Gated on `ads.view`. Newest first (`proposed_at`, then `id`), at most `limit` (default and maximum
    200) a page. `pending` changes wait for a person; `applied` ones carry `undoable` and `undo_until`
    (30 days). `page.next_cursor` follows on to the next page, so every change is reachable (the History
    tab pages with `history=true` and "Show more", ZAPOLISH1115). An unreadable `cursor` or a non-
    integer `limit` is a 422.

    Args:
        org_id (UUID | Unset):
        status (AdsChangeStatus | Unset):
        connection_id (UUID | Unset):
        history (bool | Unset):
        limit (int | Unset):  Default: 200.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsChangesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        connection_id=connection_id,
        history=history,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: AdsChangeStatus | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    history: bool | Unset = UNSET,
    limit: int | Unset = 200,
    cursor: str | Unset = UNSET,
) -> Error | ListAdsChangesResponse200 | None:
    """The approve-first queue and the change history.

     Gated on `ads.view`. Newest first (`proposed_at`, then `id`), at most `limit` (default and maximum
    200) a page. `pending` changes wait for a person; `applied` ones carry `undoable` and `undo_until`
    (30 days). `page.next_cursor` follows on to the next page, so every change is reachable (the History
    tab pages with `history=true` and "Show more", ZAPOLISH1115). An unreadable `cursor` or a non-
    integer `limit` is a 422.

    Args:
        org_id (UUID | Unset):
        status (AdsChangeStatus | Unset):
        connection_id (UUID | Unset):
        history (bool | Unset):
        limit (int | Unset):  Default: 200.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsChangesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            status=status,
            connection_id=connection_id,
            history=history,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
