import datetime
from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_chat_widget_report_export import GetChatWidgetReportExport
from ...models.get_chat_widget_report_response_200 import GetChatWidgetReportResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    widget_id: UUID,
    *,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    export: GetChatWidgetReportExport | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_from_: str | Unset = UNSET
    if not isinstance(from_, Unset):
        json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to: str | Unset = UNSET
    if not isinstance(to, Unset):
        json_to = to.isoformat()
    params["to"] = json_to

    json_export: str | Unset = UNSET
    if not isinstance(export, Unset):
        json_export = export.value

    params["export"] = json_export

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/chat/widgets/{widget_id}/reports".format(
            widget_id=quote(str(widget_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetChatWidgetReportResponse200 | None:
    if response.status_code == 200:
        response_200 = GetChatWidgetReportResponse200.from_dict(response.json())

        return response_200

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetChatWidgetReportResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    export: GetChatWidgetReportExport | Unset = UNSET,
) -> Response[Error | GetChatWidgetReportResponse200]:
    """Chat reports for this widget, per day, with range totals (ANS-126).

     Requires `livechat.view` or `livechat.manage`. Chats, AI resolved, missed, average first reply time
    and visitor ratings per UTC day of the chat's start, every day in the range included. Defaults to
    the last 30 days; a range is capped at 366 days and an unreadable date falls back to the default.
    `export=csv` returns the day rows as CSV.

    Args:
        widget_id (UUID):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        export (GetChatWidgetReportExport | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetChatWidgetReportResponse200]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
        from_=from_,
        to=to,
        export=export,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    export: GetChatWidgetReportExport | Unset = UNSET,
) -> Error | GetChatWidgetReportResponse200 | None:
    """Chat reports for this widget, per day, with range totals (ANS-126).

     Requires `livechat.view` or `livechat.manage`. Chats, AI resolved, missed, average first reply time
    and visitor ratings per UTC day of the chat's start, every day in the range included. Defaults to
    the last 30 days; a range is capped at 366 days and an unreadable date falls back to the default.
    `export=csv` returns the day rows as CSV.

    Args:
        widget_id (UUID):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        export (GetChatWidgetReportExport | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetChatWidgetReportResponse200
    """

    return sync_detailed(
        widget_id=widget_id,
        client=client,
        from_=from_,
        to=to,
        export=export,
    ).parsed


async def asyncio_detailed(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    export: GetChatWidgetReportExport | Unset = UNSET,
) -> Response[Error | GetChatWidgetReportResponse200]:
    """Chat reports for this widget, per day, with range totals (ANS-126).

     Requires `livechat.view` or `livechat.manage`. Chats, AI resolved, missed, average first reply time
    and visitor ratings per UTC day of the chat's start, every day in the range included. Defaults to
    the last 30 days; a range is capped at 366 days and an unreadable date falls back to the default.
    `export=csv` returns the day rows as CSV.

    Args:
        widget_id (UUID):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        export (GetChatWidgetReportExport | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetChatWidgetReportResponse200]
    """

    kwargs = _get_kwargs(
        widget_id=widget_id,
        from_=from_,
        to=to,
        export=export,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    widget_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    export: GetChatWidgetReportExport | Unset = UNSET,
) -> Error | GetChatWidgetReportResponse200 | None:
    """Chat reports for this widget, per day, with range totals (ANS-126).

     Requires `livechat.view` or `livechat.manage`. Chats, AI resolved, missed, average first reply time
    and visitor ratings per UTC day of the chat's start, every day in the range included. Defaults to
    the last 30 days; a range is capped at 366 days and an unreadable date falls back to the default.
    `export=csv` returns the day rows as CSV.

    Args:
        widget_id (UUID):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        export (GetChatWidgetReportExport | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetChatWidgetReportResponse200
    """

    return (
        await asyncio_detailed(
            widget_id=widget_id,
            client=client,
            from_=from_,
            to=to,
            export=export,
        )
    ).parsed
