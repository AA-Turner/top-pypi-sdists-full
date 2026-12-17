import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.audit_log_page import AuditLogPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    action: str | Unset = UNSET,
    area: str | Unset = UNSET,
    actor: str | Unset = UNSET,
    target: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["action"] = action

    params["area"] = area

    params["actor"] = actor

    params["target"] = target

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/audit",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AuditLogPage | Error | None:
    if response.status_code == 200:
        response_200 = AuditLogPage.from_dict(response.json())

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
) -> Response[AuditLogPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    action: str | Unset = UNSET,
    area: str | Unset = UNSET,
    actor: str | Unset = UNSET,
    target: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> Response[AuditLogPage | Error]:
    """Read the organization's audit log.

     Returns the append-only record of privileged actions taken in the tenant — including staff access —
    **newest first**, ordered by the sortable id, with older entries reachable by paging the cursor. (It
    described itself as `oldest → newest` made every collection newest-first: for an audit feed the
    answer to "what just happened here?" was on the last page.) The actor's IP is not exposed here (it
    is admin-console only). Requires `audit.read`.

    **Some rows are staff-only and a customer reader never receives them**: the platform's own failed-
    power-off alerts (`compute.usage.power_off_stuck`, `compute.usage.power_off_recovered`), our abuse
    review (every `abuseguard.*` action) and the platform's stock watch (every `offering.stock.*`
    action) are omitted from a customer's feed (even when filtered by that `action`); a staff reader
    receives them whole.

    **An undeclared query parameter is refused with `422`, never ignored.** A filter this endpoint does
    not read used to answer `200` with the whole log, which is indistinguishable from a real answer and
    reads as "there is a lot of history here" rather than "the filter was dropped". Every parameter
    below is read.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (str | Unset):
        area (str | Unset):
        actor (str | Unset):
        target (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AuditLogPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        action=action,
        area=area,
        actor=actor,
        target=target,
        since=since,
        until=until,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    action: str | Unset = UNSET,
    area: str | Unset = UNSET,
    actor: str | Unset = UNSET,
    target: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> AuditLogPage | Error | None:
    """Read the organization's audit log.

     Returns the append-only record of privileged actions taken in the tenant — including staff access —
    **newest first**, ordered by the sortable id, with older entries reachable by paging the cursor. (It
    described itself as `oldest → newest` made every collection newest-first: for an audit feed the
    answer to "what just happened here?" was on the last page.) The actor's IP is not exposed here (it
    is admin-console only). Requires `audit.read`.

    **Some rows are staff-only and a customer reader never receives them**: the platform's own failed-
    power-off alerts (`compute.usage.power_off_stuck`, `compute.usage.power_off_recovered`), our abuse
    review (every `abuseguard.*` action) and the platform's stock watch (every `offering.stock.*`
    action) are omitted from a customer's feed (even when filtered by that `action`); a staff reader
    receives them whole.

    **An undeclared query parameter is refused with `422`, never ignored.** A filter this endpoint does
    not read used to answer `200` with the whole log, which is indistinguishable from a real answer and
    reads as "there is a lot of history here" rather than "the filter was dropped". Every parameter
    below is read.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (str | Unset):
        area (str | Unset):
        actor (str | Unset):
        target (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AuditLogPage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        action=action,
        area=area,
        actor=actor,
        target=target,
        since=since,
        until=until,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    action: str | Unset = UNSET,
    area: str | Unset = UNSET,
    actor: str | Unset = UNSET,
    target: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> Response[AuditLogPage | Error]:
    """Read the organization's audit log.

     Returns the append-only record of privileged actions taken in the tenant — including staff access —
    **newest first**, ordered by the sortable id, with older entries reachable by paging the cursor. (It
    described itself as `oldest → newest` made every collection newest-first: for an audit feed the
    answer to "what just happened here?" was on the last page.) The actor's IP is not exposed here (it
    is admin-console only). Requires `audit.read`.

    **Some rows are staff-only and a customer reader never receives them**: the platform's own failed-
    power-off alerts (`compute.usage.power_off_stuck`, `compute.usage.power_off_recovered`), our abuse
    review (every `abuseguard.*` action) and the platform's stock watch (every `offering.stock.*`
    action) are omitted from a customer's feed (even when filtered by that `action`); a staff reader
    receives them whole.

    **An undeclared query parameter is refused with `422`, never ignored.** A filter this endpoint does
    not read used to answer `200` with the whole log, which is indistinguishable from a real answer and
    reads as "there is a lot of history here" rather than "the filter was dropped". Every parameter
    below is read.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (str | Unset):
        area (str | Unset):
        actor (str | Unset):
        target (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AuditLogPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        action=action,
        area=area,
        actor=actor,
        target=target,
        since=since,
        until=until,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    action: str | Unset = UNSET,
    area: str | Unset = UNSET,
    actor: str | Unset = UNSET,
    target: str | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
) -> AuditLogPage | Error | None:
    """Read the organization's audit log.

     Returns the append-only record of privileged actions taken in the tenant — including staff access —
    **newest first**, ordered by the sortable id, with older entries reachable by paging the cursor. (It
    described itself as `oldest → newest` made every collection newest-first: for an audit feed the
    answer to "what just happened here?" was on the last page.) The actor's IP is not exposed here (it
    is admin-console only). Requires `audit.read`.

    **Some rows are staff-only and a customer reader never receives them**: the platform's own failed-
    power-off alerts (`compute.usage.power_off_stuck`, `compute.usage.power_off_recovered`), our abuse
    review (every `abuseguard.*` action) and the platform's stock watch (every `offering.stock.*`
    action) are omitted from a customer's feed (even when filtered by that `action`); a staff reader
    receives them whole.

    **An undeclared query parameter is refused with `422`, never ignored.** A filter this endpoint does
    not read used to answer `200` with the whole log, which is indistinguishable from a real answer and
    reads as "there is a lot of history here" rather than "the filter was dropped". Every parameter
    below is read.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (str | Unset):
        area (str | Unset):
        actor (str | Unset):
        target (str | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AuditLogPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            action=action,
            area=area,
            actor=actor,
            target=target,
            since=since,
            until=until,
        )
    ).parsed
