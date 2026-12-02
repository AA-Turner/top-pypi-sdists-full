from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_list_platform_errors_status import AdminListPlatformErrorsStatus
from ...models.error import Error
from ...models.platform_error_list_envelope import PlatformErrorListEnvelope
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: AdminListPlatformErrorsStatus | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform-errors",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformErrorListEnvelope | None:
    if response.status_code == 200:
        response_200 = PlatformErrorListEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PlatformErrorListEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: AdminListPlatformErrorsStatus | Unset = UNSET,
) -> Response[Error | PlatformErrorListEnvelope]:
    """What the engine is throwing, grouped by code site, with what to do (staff).

     The staff error screen. Asked on 2026-09-08 for one reason, in the owner's words: *"where do i see
    these errors and why does our own app/admin not show me or suggest things that need checking?"* —
    after a third-party weekly digest reported 8,750 exceptions against 13 sessions with no indication
    of what any of them meant.

    Rows are **one per code site**, never one per occurrence. The fingerprint is `class + logger +
    module + line` and deliberately excludes the message: measured on the live project, every
    `CloudflareCdnZoneNotOnAccountError` names its site in the message, so a message-keyed grouping
    makes one issue per site and a screen nobody can read — while 7,722 `SyncUnsupportedError` events
    were a single line of code refusing the same repository once an hour.

    `guidance` is a **slug**, not a sentence: the wording lives in the console where it can be
    translated. An unrecognised error returns `unknown`, whose sentence says so rather than guessing — a
    confident wrong instruction sends somebody to fix a thing that is not broken.

    ⛔ `health` is not decoration. An empty `rows` array is what a healthy platform looks like **and**
    what a dead handler looks like; they are the same JSON. A synthetic heartbeat is recorded on a
    schedule and `health.stale` says whether this list is still being written to at all. Requires staff
    + `platform.observability.read`.

    Args:
        status (AdminListPlatformErrorsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformErrorListEnvelope]
    """

    kwargs = _get_kwargs(
        status=status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: AdminListPlatformErrorsStatus | Unset = UNSET,
) -> Error | PlatformErrorListEnvelope | None:
    """What the engine is throwing, grouped by code site, with what to do (staff).

     The staff error screen. Asked on 2026-09-08 for one reason, in the owner's words: *"where do i see
    these errors and why does our own app/admin not show me or suggest things that need checking?"* —
    after a third-party weekly digest reported 8,750 exceptions against 13 sessions with no indication
    of what any of them meant.

    Rows are **one per code site**, never one per occurrence. The fingerprint is `class + logger +
    module + line` and deliberately excludes the message: measured on the live project, every
    `CloudflareCdnZoneNotOnAccountError` names its site in the message, so a message-keyed grouping
    makes one issue per site and a screen nobody can read — while 7,722 `SyncUnsupportedError` events
    were a single line of code refusing the same repository once an hour.

    `guidance` is a **slug**, not a sentence: the wording lives in the console where it can be
    translated. An unrecognised error returns `unknown`, whose sentence says so rather than guessing — a
    confident wrong instruction sends somebody to fix a thing that is not broken.

    ⛔ `health` is not decoration. An empty `rows` array is what a healthy platform looks like **and**
    what a dead handler looks like; they are the same JSON. A synthetic heartbeat is recorded on a
    schedule and `health.stale` says whether this list is still being written to at all. Requires staff
    + `platform.observability.read`.

    Args:
        status (AdminListPlatformErrorsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformErrorListEnvelope
    """

    return sync_detailed(
        client=client,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: AdminListPlatformErrorsStatus | Unset = UNSET,
) -> Response[Error | PlatformErrorListEnvelope]:
    """What the engine is throwing, grouped by code site, with what to do (staff).

     The staff error screen. Asked on 2026-09-08 for one reason, in the owner's words: *"where do i see
    these errors and why does our own app/admin not show me or suggest things that need checking?"* —
    after a third-party weekly digest reported 8,750 exceptions against 13 sessions with no indication
    of what any of them meant.

    Rows are **one per code site**, never one per occurrence. The fingerprint is `class + logger +
    module + line` and deliberately excludes the message: measured on the live project, every
    `CloudflareCdnZoneNotOnAccountError` names its site in the message, so a message-keyed grouping
    makes one issue per site and a screen nobody can read — while 7,722 `SyncUnsupportedError` events
    were a single line of code refusing the same repository once an hour.

    `guidance` is a **slug**, not a sentence: the wording lives in the console where it can be
    translated. An unrecognised error returns `unknown`, whose sentence says so rather than guessing — a
    confident wrong instruction sends somebody to fix a thing that is not broken.

    ⛔ `health` is not decoration. An empty `rows` array is what a healthy platform looks like **and**
    what a dead handler looks like; they are the same JSON. A synthetic heartbeat is recorded on a
    schedule and `health.stale` says whether this list is still being written to at all. Requires staff
    + `platform.observability.read`.

    Args:
        status (AdminListPlatformErrorsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformErrorListEnvelope]
    """

    kwargs = _get_kwargs(
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: AdminListPlatformErrorsStatus | Unset = UNSET,
) -> Error | PlatformErrorListEnvelope | None:
    """What the engine is throwing, grouped by code site, with what to do (staff).

     The staff error screen. Asked on 2026-09-08 for one reason, in the owner's words: *"where do i see
    these errors and why does our own app/admin not show me or suggest things that need checking?"* —
    after a third-party weekly digest reported 8,750 exceptions against 13 sessions with no indication
    of what any of them meant.

    Rows are **one per code site**, never one per occurrence. The fingerprint is `class + logger +
    module + line` and deliberately excludes the message: measured on the live project, every
    `CloudflareCdnZoneNotOnAccountError` names its site in the message, so a message-keyed grouping
    makes one issue per site and a screen nobody can read — while 7,722 `SyncUnsupportedError` events
    were a single line of code refusing the same repository once an hour.

    `guidance` is a **slug**, not a sentence: the wording lives in the console where it can be
    translated. An unrecognised error returns `unknown`, whose sentence says so rather than guessing — a
    confident wrong instruction sends somebody to fix a thing that is not broken.

    ⛔ `health` is not decoration. An empty `rows` array is what a healthy platform looks like **and**
    what a dead handler looks like; they are the same JSON. A synthetic heartbeat is recorded on a
    schedule and `health.stale` says whether this list is still being written to at all. Requires staff
    + `platform.observability.read`.

    Args:
        status (AdminListPlatformErrorsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformErrorListEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
        )
    ).parsed
