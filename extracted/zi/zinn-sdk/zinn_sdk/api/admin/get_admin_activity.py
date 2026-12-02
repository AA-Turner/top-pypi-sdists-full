import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_activity_hours import GetAdminActivityHours
from ...models.get_admin_activity_response_200 import GetAdminActivityResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    hours: GetAdminActivityHours | Unset = GetAdminActivityHours.VALUE_1,
    group: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    org: UUID | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_hours: str | Unset = UNSET
    if not isinstance(hours, Unset):
        json_hours = hours.value

    params["hours"] = json_hours

    params["group"] = group

    params["kind"] = kind

    json_org: str | Unset = UNSET
    if not isinstance(org, Unset):
        json_org = str(org)
    params["org"] = json_org

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/activity",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdminActivityResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdminActivityResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdminActivityResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    hours: GetAdminActivityHours | Unset = GetAdminActivityHours.VALUE_1,
    group: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    org: UUID | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
) -> Response[Error | GetAdminActivityResponse200]:
    """Activity — what customers are doing in the app, newest first, with counts per kind.

     Owner 2026-11-22. Servers ordered/built/failed/deleted/resized/moved, panels enrolled or failed,
    sites added/deleted/moved to a server, migrations in (started/finished/failed), sign-ups, trials
    (started/converted/expired/cancelled), first payments, domains registered or transferred, plan
    changes and cancellations, bans and flags. Read from the event ledger, the audit trail and the
    import jobs; our own and test organisations are excluded. Each item carries the org id, plan, trial
    yes/no, product line and an admin link — ids only. The same reader feeds the hourly owner e-mail.
    Requires staff + `customer.view`.

    Args:
        hours (GetAdminActivityHours | Unset):  Default: GetAdminActivityHours.VALUE_1.
        group (str | Unset):
        kind (str | Unset):
        org (UUID | Unset):
        since (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminActivityResponse200]
    """

    kwargs = _get_kwargs(
        hours=hours,
        group=group,
        kind=kind,
        org=org,
        since=since,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    hours: GetAdminActivityHours | Unset = GetAdminActivityHours.VALUE_1,
    group: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    org: UUID | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
) -> Error | GetAdminActivityResponse200 | None:
    """Activity — what customers are doing in the app, newest first, with counts per kind.

     Owner 2026-11-22. Servers ordered/built/failed/deleted/resized/moved, panels enrolled or failed,
    sites added/deleted/moved to a server, migrations in (started/finished/failed), sign-ups, trials
    (started/converted/expired/cancelled), first payments, domains registered or transferred, plan
    changes and cancellations, bans and flags. Read from the event ledger, the audit trail and the
    import jobs; our own and test organisations are excluded. Each item carries the org id, plan, trial
    yes/no, product line and an admin link — ids only. The same reader feeds the hourly owner e-mail.
    Requires staff + `customer.view`.

    Args:
        hours (GetAdminActivityHours | Unset):  Default: GetAdminActivityHours.VALUE_1.
        group (str | Unset):
        kind (str | Unset):
        org (UUID | Unset):
        since (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminActivityResponse200
    """

    return sync_detailed(
        client=client,
        hours=hours,
        group=group,
        kind=kind,
        org=org,
        since=since,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    hours: GetAdminActivityHours | Unset = GetAdminActivityHours.VALUE_1,
    group: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    org: UUID | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
) -> Response[Error | GetAdminActivityResponse200]:
    """Activity — what customers are doing in the app, newest first, with counts per kind.

     Owner 2026-11-22. Servers ordered/built/failed/deleted/resized/moved, panels enrolled or failed,
    sites added/deleted/moved to a server, migrations in (started/finished/failed), sign-ups, trials
    (started/converted/expired/cancelled), first payments, domains registered or transferred, plan
    changes and cancellations, bans and flags. Read from the event ledger, the audit trail and the
    import jobs; our own and test organisations are excluded. Each item carries the org id, plan, trial
    yes/no, product line and an admin link — ids only. The same reader feeds the hourly owner e-mail.
    Requires staff + `customer.view`.

    Args:
        hours (GetAdminActivityHours | Unset):  Default: GetAdminActivityHours.VALUE_1.
        group (str | Unset):
        kind (str | Unset):
        org (UUID | Unset):
        since (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminActivityResponse200]
    """

    kwargs = _get_kwargs(
        hours=hours,
        group=group,
        kind=kind,
        org=org,
        since=since,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    hours: GetAdminActivityHours | Unset = GetAdminActivityHours.VALUE_1,
    group: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    org: UUID | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
) -> Error | GetAdminActivityResponse200 | None:
    """Activity — what customers are doing in the app, newest first, with counts per kind.

     Owner 2026-11-22. Servers ordered/built/failed/deleted/resized/moved, panels enrolled or failed,
    sites added/deleted/moved to a server, migrations in (started/finished/failed), sign-ups, trials
    (started/converted/expired/cancelled), first payments, domains registered or transferred, plan
    changes and cancellations, bans and flags. Read from the event ledger, the audit trail and the
    import jobs; our own and test organisations are excluded. Each item carries the org id, plan, trial
    yes/no, product line and an admin link — ids only. The same reader feeds the hourly owner e-mail.
    Requires staff + `customer.view`.

    Args:
        hours (GetAdminActivityHours | Unset):  Default: GetAdminActivityHours.VALUE_1.
        group (str | Unset):
        kind (str | Unset):
        org (UUID | Unset):
        since (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminActivityResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            hours=hours,
            group=group,
            kind=kind,
            org=org,
            since=since,
        )
    ).parsed
