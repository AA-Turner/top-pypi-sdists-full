from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_lead_store_share_outbound_room_project import GetLeadStoreShareOutboundRoomProject
from ...models.get_lead_store_share_outbound_room_response_200 import GetLeadStoreShareOutboundRoomResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    project: GetLeadStoreShareOutboundRoomProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/leadstore/share/outbound/room",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | GetLeadStoreShareOutboundRoomResponse200 | None:
    if response.status_code == 200:
        response_200 = GetLeadStoreShareOutboundRoomResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 403:
        response_403 = cast(Any, None)
        return response_403

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | GetLeadStoreShareOutboundRoomResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundRoomProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | GetLeadStoreShareOutboundRoomResponse200]:
    """A sister project reads each of its outbound pools' sending room for today.

     Signed exactly like `/v1/leadstore/share/outbound/status` (no body). Per pool, on today's UTC day:
    the healthy house boxes, their summed prospect limit (the warm-up ramp, the spam-rate gate and the
    pool target, as the sender reads them), the mail they sent today, `send_room` (limit less sent,
    never below 0, and 0 while the pool is paused), `backlog_today` (active enrolments due before UTC
    midnight, any step, plus queued rows not yet imported whose hold ends today), `room` (`send_room`
    less `backlog_today` without the queued rows that carry a hold reason, which cannot go today, never
    below 0: the NEW rows the pool can still send today; when another project's house sequences share
    the pool's boxes, at least half of `send_room` less the project's OWN backlog) and the project's
    rows still `queued`. Read-only; the caller paces its pushes with `room`.

    Args:
        project (GetLeadStoreShareOutboundRoomProject):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GetLeadStoreShareOutboundRoomResponse200]
    """

    kwargs = _get_kwargs(
        project=project,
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
    project: GetLeadStoreShareOutboundRoomProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | GetLeadStoreShareOutboundRoomResponse200 | None:
    """A sister project reads each of its outbound pools' sending room for today.

     Signed exactly like `/v1/leadstore/share/outbound/status` (no body). Per pool, on today's UTC day:
    the healthy house boxes, their summed prospect limit (the warm-up ramp, the spam-rate gate and the
    pool target, as the sender reads them), the mail they sent today, `send_room` (limit less sent,
    never below 0, and 0 while the pool is paused), `backlog_today` (active enrolments due before UTC
    midnight, any step, plus queued rows not yet imported whose hold ends today), `room` (`send_room`
    less `backlog_today` without the queued rows that carry a hold reason, which cannot go today, never
    below 0: the NEW rows the pool can still send today; when another project's house sequences share
    the pool's boxes, at least half of `send_room` less the project's OWN backlog) and the project's
    rows still `queued`. Read-only; the caller paces its pushes with `room`.

    Args:
        project (GetLeadStoreShareOutboundRoomProject):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GetLeadStoreShareOutboundRoomResponse200
    """

    return sync_detailed(
        client=client,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundRoomProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | GetLeadStoreShareOutboundRoomResponse200]:
    """A sister project reads each of its outbound pools' sending room for today.

     Signed exactly like `/v1/leadstore/share/outbound/status` (no body). Per pool, on today's UTC day:
    the healthy house boxes, their summed prospect limit (the warm-up ramp, the spam-rate gate and the
    pool target, as the sender reads them), the mail they sent today, `send_room` (limit less sent,
    never below 0, and 0 while the pool is paused), `backlog_today` (active enrolments due before UTC
    midnight, any step, plus queued rows not yet imported whose hold ends today), `room` (`send_room`
    less `backlog_today` without the queued rows that carry a hold reason, which cannot go today, never
    below 0: the NEW rows the pool can still send today; when another project's house sequences share
    the pool's boxes, at least half of `send_room` less the project's OWN backlog) and the project's
    rows still `queued`. Read-only; the caller paces its pushes with `room`.

    Args:
        project (GetLeadStoreShareOutboundRoomProject):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GetLeadStoreShareOutboundRoomResponse200]
    """

    kwargs = _get_kwargs(
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundRoomProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | GetLeadStoreShareOutboundRoomResponse200 | None:
    """A sister project reads each of its outbound pools' sending room for today.

     Signed exactly like `/v1/leadstore/share/outbound/status` (no body). Per pool, on today's UTC day:
    the healthy house boxes, their summed prospect limit (the warm-up ramp, the spam-rate gate and the
    pool target, as the sender reads them), the mail they sent today, `send_room` (limit less sent,
    never below 0, and 0 while the pool is paused), `backlog_today` (active enrolments due before UTC
    midnight, any step, plus queued rows not yet imported whose hold ends today), `room` (`send_room`
    less `backlog_today` without the queued rows that carry a hold reason, which cannot go today, never
    below 0: the NEW rows the pool can still send today; when another project's house sequences share
    the pool's boxes, at least half of `send_room` less the project's OWN backlog) and the project's
    rows still `queued`. Read-only; the caller paces its pushes with `room`.

    Args:
        project (GetLeadStoreShareOutboundRoomProject):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GetLeadStoreShareOutboundRoomResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            project=project,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
