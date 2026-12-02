from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_verification_queue import AdminVerificationQueue
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    verification_state: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["verification_state"] = verification_state

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/verifications",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminVerificationQueue | Error | None:
    if response.status_code == 200:
        response_200 = AdminVerificationQueue.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminVerificationQueue | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    verification_state: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminVerificationQueue | Error]:
    """The seller identity-check queue, filterable by state.

     docs/82 §7a, whose requirement for this surface is *"no gaps here"*.

    ⛔ `verification_state=none` selects sellers with **no file at all** — the population the filter
    exists for. A filter that could only name states a row can hold would silently exclude exactly the
    people who have not started.

    ⚠️ Newest first: the cursor is a keyset over the row id and replaces any other ordering. A reviewer
    reaches the oldest outstanding file by filtering on `submitted`.

    Args:
        verification_state (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVerificationQueue | Error]
    """

    kwargs = _get_kwargs(
        verification_state=verification_state,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    verification_state: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminVerificationQueue | Error | None:
    """The seller identity-check queue, filterable by state.

     docs/82 §7a, whose requirement for this surface is *"no gaps here"*.

    ⛔ `verification_state=none` selects sellers with **no file at all** — the population the filter
    exists for. A filter that could only name states a row can hold would silently exclude exactly the
    people who have not started.

    ⚠️ Newest first: the cursor is a keyset over the row id and replaces any other ordering. A reviewer
    reaches the oldest outstanding file by filtering on `submitted`.

    Args:
        verification_state (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVerificationQueue | Error
    """

    return sync_detailed(
        client=client,
        verification_state=verification_state,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    verification_state: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminVerificationQueue | Error]:
    """The seller identity-check queue, filterable by state.

     docs/82 §7a, whose requirement for this surface is *"no gaps here"*.

    ⛔ `verification_state=none` selects sellers with **no file at all** — the population the filter
    exists for. A filter that could only name states a row can hold would silently exclude exactly the
    people who have not started.

    ⚠️ Newest first: the cursor is a keyset over the row id and replaces any other ordering. A reviewer
    reaches the oldest outstanding file by filtering on `submitted`.

    Args:
        verification_state (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVerificationQueue | Error]
    """

    kwargs = _get_kwargs(
        verification_state=verification_state,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    verification_state: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminVerificationQueue | Error | None:
    """The seller identity-check queue, filterable by state.

     docs/82 §7a, whose requirement for this surface is *"no gaps here"*.

    ⛔ `verification_state=none` selects sellers with **no file at all** — the population the filter
    exists for. A filter that could only name states a row can hold would silently exclude exactly the
    people who have not started.

    ⚠️ Newest first: the cursor is a keyset over the row id and replaces any other ordering. A reviewer
    reaches the oldest outstanding file by filtering on `submitted`.

    Args:
        verification_state (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVerificationQueue | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            verification_state=verification_state,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
