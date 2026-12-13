import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_entry_page import TimeEntryPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    client_id: UUID | Unset = UNSET,
    project_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    billed: bool | Unset = UNSET,
    board_card_id: UUID | Unset = UNSET,
    has_proof: bool | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_client_id: str | Unset = UNSET
    if not isinstance(client_id, Unset):
        json_client_id = str(client_id)
    params["client_id"] = json_client_id

    json_project_id: str | Unset = UNSET
    if not isinstance(project_id, Unset):
        json_project_id = str(project_id)
    params["project_id"] = json_project_id

    json_user_id: str | Unset = UNSET
    if not isinstance(user_id, Unset):
        json_user_id = str(user_id)
    params["user_id"] = json_user_id

    json_from_: str | Unset = UNSET
    if not isinstance(from_, Unset):
        json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to: str | Unset = UNSET
    if not isinstance(to, Unset):
        json_to = to.isoformat()
    params["to"] = json_to

    params["billed"] = billed

    json_board_card_id: str | Unset = UNSET
    if not isinstance(board_card_id, Unset):
        json_board_card_id = str(board_card_id)
    params["board_card_id"] = json_board_card_id

    params["has_proof"] = has_proof

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/time/entries",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeEntryPage | None:
    if response.status_code == 200:
        response_200 = TimeEntryPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TimeEntryPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    project_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    billed: bool | Unset = UNSET,
    board_card_id: UUID | Unset = UNSET,
    has_proof: bool | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeEntryPage]:
    """The timesheet.

     Logged minutes, newest first. An entry that has not been billed carries `rate_minor_per_hour` — the
    rate that WOULD apply, resolved against its own `work_date` — so the timesheet shows what an hour is
    worth before it is invoiced.

    ⛔ `null` there means **unpriced**, not free. Work with no rate card is shown as unpriced with the
    remedy on the screen; it is never invoiced at zero, because billing it at zero would take it out of
    the unbilled pool for ever and the agency could never charge for it once the rate was set.

    Args:
        client_id (UUID | Unset):
        project_id (UUID | Unset):
        user_id (UUID | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        billed (bool | Unset):
        board_card_id (UUID | Unset):
        has_proof (bool | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeEntryPage]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        project_id=project_id,
        user_id=user_id,
        from_=from_,
        to=to,
        billed=billed,
        board_card_id=board_card_id,
        has_proof=has_proof,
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
    client_id: UUID | Unset = UNSET,
    project_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    billed: bool | Unset = UNSET,
    board_card_id: UUID | Unset = UNSET,
    has_proof: bool | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeEntryPage | None:
    """The timesheet.

     Logged minutes, newest first. An entry that has not been billed carries `rate_minor_per_hour` — the
    rate that WOULD apply, resolved against its own `work_date` — so the timesheet shows what an hour is
    worth before it is invoiced.

    ⛔ `null` there means **unpriced**, not free. Work with no rate card is shown as unpriced with the
    remedy on the screen; it is never invoiced at zero, because billing it at zero would take it out of
    the unbilled pool for ever and the agency could never charge for it once the rate was set.

    Args:
        client_id (UUID | Unset):
        project_id (UUID | Unset):
        user_id (UUID | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        billed (bool | Unset):
        board_card_id (UUID | Unset):
        has_proof (bool | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeEntryPage
    """

    return sync_detailed(
        client=client,
        client_id=client_id,
        project_id=project_id,
        user_id=user_id,
        from_=from_,
        to=to,
        billed=billed,
        board_card_id=board_card_id,
        has_proof=has_proof,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    project_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    billed: bool | Unset = UNSET,
    board_card_id: UUID | Unset = UNSET,
    has_proof: bool | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeEntryPage]:
    """The timesheet.

     Logged minutes, newest first. An entry that has not been billed carries `rate_minor_per_hour` — the
    rate that WOULD apply, resolved against its own `work_date` — so the timesheet shows what an hour is
    worth before it is invoiced.

    ⛔ `null` there means **unpriced**, not free. Work with no rate card is shown as unpriced with the
    remedy on the screen; it is never invoiced at zero, because billing it at zero would take it out of
    the unbilled pool for ever and the agency could never charge for it once the rate was set.

    Args:
        client_id (UUID | Unset):
        project_id (UUID | Unset):
        user_id (UUID | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        billed (bool | Unset):
        board_card_id (UUID | Unset):
        has_proof (bool | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeEntryPage]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        project_id=project_id,
        user_id=user_id,
        from_=from_,
        to=to,
        billed=billed,
        board_card_id=board_card_id,
        has_proof=has_proof,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    project_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    billed: bool | Unset = UNSET,
    board_card_id: UUID | Unset = UNSET,
    has_proof: bool | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeEntryPage | None:
    """The timesheet.

     Logged minutes, newest first. An entry that has not been billed carries `rate_minor_per_hour` — the
    rate that WOULD apply, resolved against its own `work_date` — so the timesheet shows what an hour is
    worth before it is invoiced.

    ⛔ `null` there means **unpriced**, not free. Work with no rate card is shown as unpriced with the
    remedy on the screen; it is never invoiced at zero, because billing it at zero would take it out of
    the unbilled pool for ever and the agency could never charge for it once the rate was set.

    Args:
        client_id (UUID | Unset):
        project_id (UUID | Unset):
        user_id (UUID | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        billed (bool | Unset):
        board_card_id (UUID | Unset):
        has_proof (bool | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeEntryPage
    """

    return (
        await asyncio_detailed(
            client=client,
            client_id=client_id,
            project_id=project_id,
            user_id=user_id,
            from_=from_,
            to=to,
            billed=billed,
            board_card_id=board_card_id,
            has_proof=has_proof,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
