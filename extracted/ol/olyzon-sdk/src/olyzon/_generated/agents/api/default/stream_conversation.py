from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    id: str,
    *,
    cursor: str | Unset = UNSET,
    last_event_id: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(last_event_id, Unset):
        headers["Last-Event-ID"] = last_event_id

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/conversations/{id}/stream".format(
            id=quote(str(id), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = cast(Any, None)
        return response_200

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
    id: str,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    last_event_id: str | Unset = UNSET,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Follows a conversation's record as it is written: the entries after
    `cursor` (all of them without one), oldest first, then each new one as it
    is recorded, until the caller leaves. A dropped connection resumes from
    the last event's `id` (`cursor`, or `Last-Event-ID` as a browser sends it).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        cursor (str | Unset): Where a screen resumes following a conversation: the last event's
            `id`,
            the `seq` of the last entry it has, or `<seq>:<turnId>:<n>` after a delta.
        last_event_id (str | Unset): Where a screen resumes following a conversation: the last
            event's `id`,
            the `seq` of the last entry it has, or `<seq>:<turnId>:<n>` after a delta.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        cursor=cursor,
        last_event_id=last_event_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    last_event_id: str | Unset = UNSET,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Follows a conversation's record as it is written: the entries after
    `cursor` (all of them without one), oldest first, then each new one as it
    is recorded, until the caller leaves. A dropped connection resumes from
    the last event's `id` (`cursor`, or `Last-Event-ID` as a browser sends it).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        cursor (str | Unset): Where a screen resumes following a conversation: the last event's
            `id`,
            the `seq` of the last entry it has, or `<seq>:<turnId>:<n>` after a delta.
        last_event_id (str | Unset): Where a screen resumes following a conversation: the last
            event's `id`,
            the `seq` of the last entry it has, or `<seq>:<turnId>:<n>` after a delta.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
        cursor=cursor,
        last_event_id=last_event_id,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    last_event_id: str | Unset = UNSET,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Follows a conversation's record as it is written: the entries after
    `cursor` (all of them without one), oldest first, then each new one as it
    is recorded, until the caller leaves. A dropped connection resumes from
    the last event's `id` (`cursor`, or `Last-Event-ID` as a browser sends it).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        cursor (str | Unset): Where a screen resumes following a conversation: the last event's
            `id`,
            the `seq` of the last entry it has, or `<seq>:<turnId>:<n>` after a delta.
        last_event_id (str | Unset): Where a screen resumes following a conversation: the last
            event's `id`,
            the `seq` of the last entry it has, or `<seq>:<turnId>:<n>` after a delta.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        cursor=cursor,
        last_event_id=last_event_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    last_event_id: str | Unset = UNSET,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Follows a conversation's record as it is written: the entries after
    `cursor` (all of them without one), oldest first, then each new one as it
    is recorded, until the caller leaves. A dropped connection resumes from
    the last event's `id` (`cursor`, or `Last-Event-ID` as a browser sends it).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        cursor (str | Unset): Where a screen resumes following a conversation: the last event's
            `id`,
            the `seq` of the last entry it has, or `<seq>:<turnId>:<n>` after a delta.
        last_event_id (str | Unset): Where a screen resumes following a conversation: the last
            event's `id`,
            the `seq` of the last entry it has, or `<seq>:<turnId>:<n>` after a delta.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            cursor=cursor,
            last_event_id=last_event_id,
        )
    ).parsed
