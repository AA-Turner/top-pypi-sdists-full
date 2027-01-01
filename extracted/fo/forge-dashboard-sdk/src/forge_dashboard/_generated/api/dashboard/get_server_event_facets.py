from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.get_server_event_facets_initiator_item import GetServerEventFacetsInitiatorItem
from ...models.get_server_event_facets_min_severity import GetServerEventFacetsMinSeverity
from ...models.server_event_facets import ServerEventFacets
from ...models.server_event_kind import ServerEventKind
from ...types import UNSET, Unset
from typing import cast
import datetime



def _get_kwargs(
    *,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    initiator: list[GetServerEventFacetsInitiatorItem] | Unset = UNSET,
    min_severity: GetServerEventFacetsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_type_: str | Unset = UNSET
    if not isinstance(type_, Unset):
        json_type_ = type_.value

    params["type"] = json_type_

    json_subject: list[str] | Unset = UNSET
    if not isinstance(subject, Unset):
        json_subject = subject


    params["subject"] = json_subject

    params["repo"] = repo

    json_initiator: list[str] | Unset = UNSET
    if not isinstance(initiator, Unset):
        json_initiator = []
        for initiator_item_data in initiator:
            initiator_item = initiator_item_data.value
            json_initiator.append(initiator_item)


    params["initiator"] = json_initiator

    json_min_severity: str | Unset = UNSET
    if not isinstance(min_severity, Unset):
        json_min_severity = min_severity.value

    params["minSeverity"] = json_min_severity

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
        "url": "/api/v1/server-events/facets",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | ServerEventFacets | None:
    if response.status_code == 200:
        response_200 = ServerEventFacets.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | ServerEventFacets]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    initiator: list[GetServerEventFacetsInitiatorItem] | Unset = UNSET,
    min_severity: GetServerEventFacetsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,

) -> Response[Error | ServerEventFacets]:
    """ What each filter of the server events would keep

     For each filter of the events list, the choices that still match what
    the other filters have chosen, each with how many events it keeps. A
    filter's own choice is left out of its count, so the person can still
    switch within it. The counts run over every event the server still
    keeps, not over a page. `type` always applies, so it names the tab.

    Takes the same parameters as `listServerEvents` and answers a refusal
    the same way. It ignores `limit`, `before` and `number`.

    `severity` counts each level exactly; a caller who wants "warnings and
    errors" adds `warn` and `error`. `subject` counts each event subject,
    and `repo` each repository named by an event, uncapped. `initiator`
    counts `none` for an event with no `attrs.initiator`. `window` counts
    the events in the last hour, day and week, whatever `since` and
    `until` say. A value the request chooses that the other filters rule
    out is listed with a count of 0, so a choice is never dropped silently.
    Every list is most events first, then by value, and a value with
    nothing to count is left out unless it was chosen.

    Each of the five lists is its own query over the retention window, and
    none stops early as the list's `limit` does. Repository and initiator
    have no index, so those two scan the window. Ask once per change of a
    filter, not on every keystroke.

    Args:
        type_ (ServerEventKind | Unset): What kind of thing the server did.
        subject (list[str] | Unset):
        repo (str | Unset):
        initiator (list[GetServerEventFacetsInitiatorItem] | Unset):
        min_severity (GetServerEventFacetsMinSeverity | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ServerEventFacets]
     """


    kwargs = _get_kwargs(
        type_=type_,
subject=subject,
repo=repo,
initiator=initiator,
min_severity=min_severity,
since=since,
until=until,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    initiator: list[GetServerEventFacetsInitiatorItem] | Unset = UNSET,
    min_severity: GetServerEventFacetsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,

) -> Error | ServerEventFacets | None:
    """ What each filter of the server events would keep

     For each filter of the events list, the choices that still match what
    the other filters have chosen, each with how many events it keeps. A
    filter's own choice is left out of its count, so the person can still
    switch within it. The counts run over every event the server still
    keeps, not over a page. `type` always applies, so it names the tab.

    Takes the same parameters as `listServerEvents` and answers a refusal
    the same way. It ignores `limit`, `before` and `number`.

    `severity` counts each level exactly; a caller who wants "warnings and
    errors" adds `warn` and `error`. `subject` counts each event subject,
    and `repo` each repository named by an event, uncapped. `initiator`
    counts `none` for an event with no `attrs.initiator`. `window` counts
    the events in the last hour, day and week, whatever `since` and
    `until` say. A value the request chooses that the other filters rule
    out is listed with a count of 0, so a choice is never dropped silently.
    Every list is most events first, then by value, and a value with
    nothing to count is left out unless it was chosen.

    Each of the five lists is its own query over the retention window, and
    none stops early as the list's `limit` does. Repository and initiator
    have no index, so those two scan the window. Ask once per change of a
    filter, not on every keystroke.

    Args:
        type_ (ServerEventKind | Unset): What kind of thing the server did.
        subject (list[str] | Unset):
        repo (str | Unset):
        initiator (list[GetServerEventFacetsInitiatorItem] | Unset):
        min_severity (GetServerEventFacetsMinSeverity | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ServerEventFacets
     """


    return sync_detailed(
        client=client,
type_=type_,
subject=subject,
repo=repo,
initiator=initiator,
min_severity=min_severity,
since=since,
until=until,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    initiator: list[GetServerEventFacetsInitiatorItem] | Unset = UNSET,
    min_severity: GetServerEventFacetsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,

) -> Response[Error | ServerEventFacets]:
    """ What each filter of the server events would keep

     For each filter of the events list, the choices that still match what
    the other filters have chosen, each with how many events it keeps. A
    filter's own choice is left out of its count, so the person can still
    switch within it. The counts run over every event the server still
    keeps, not over a page. `type` always applies, so it names the tab.

    Takes the same parameters as `listServerEvents` and answers a refusal
    the same way. It ignores `limit`, `before` and `number`.

    `severity` counts each level exactly; a caller who wants "warnings and
    errors" adds `warn` and `error`. `subject` counts each event subject,
    and `repo` each repository named by an event, uncapped. `initiator`
    counts `none` for an event with no `attrs.initiator`. `window` counts
    the events in the last hour, day and week, whatever `since` and
    `until` say. A value the request chooses that the other filters rule
    out is listed with a count of 0, so a choice is never dropped silently.
    Every list is most events first, then by value, and a value with
    nothing to count is left out unless it was chosen.

    Each of the five lists is its own query over the retention window, and
    none stops early as the list's `limit` does. Repository and initiator
    have no index, so those two scan the window. Ask once per change of a
    filter, not on every keystroke.

    Args:
        type_ (ServerEventKind | Unset): What kind of thing the server did.
        subject (list[str] | Unset):
        repo (str | Unset):
        initiator (list[GetServerEventFacetsInitiatorItem] | Unset):
        min_severity (GetServerEventFacetsMinSeverity | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ServerEventFacets]
     """


    kwargs = _get_kwargs(
        type_=type_,
subject=subject,
repo=repo,
initiator=initiator,
min_severity=min_severity,
since=since,
until=until,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    initiator: list[GetServerEventFacetsInitiatorItem] | Unset = UNSET,
    min_severity: GetServerEventFacetsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,

) -> Error | ServerEventFacets | None:
    """ What each filter of the server events would keep

     For each filter of the events list, the choices that still match what
    the other filters have chosen, each with how many events it keeps. A
    filter's own choice is left out of its count, so the person can still
    switch within it. The counts run over every event the server still
    keeps, not over a page. `type` always applies, so it names the tab.

    Takes the same parameters as `listServerEvents` and answers a refusal
    the same way. It ignores `limit`, `before` and `number`.

    `severity` counts each level exactly; a caller who wants "warnings and
    errors" adds `warn` and `error`. `subject` counts each event subject,
    and `repo` each repository named by an event, uncapped. `initiator`
    counts `none` for an event with no `attrs.initiator`. `window` counts
    the events in the last hour, day and week, whatever `since` and
    `until` say. A value the request chooses that the other filters rule
    out is listed with a count of 0, so a choice is never dropped silently.
    Every list is most events first, then by value, and a value with
    nothing to count is left out unless it was chosen.

    Each of the five lists is its own query over the retention window, and
    none stops early as the list's `limit` does. Repository and initiator
    have no index, so those two scan the window. Ask once per change of a
    filter, not on every keystroke.

    Args:
        type_ (ServerEventKind | Unset): What kind of thing the server did.
        subject (list[str] | Unset):
        repo (str | Unset):
        initiator (list[GetServerEventFacetsInitiatorItem] | Unset):
        min_severity (GetServerEventFacetsMinSeverity | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ServerEventFacets
     """


    return (await asyncio_detailed(
        client=client,
type_=type_,
subject=subject,
repo=repo,
initiator=initiator,
min_severity=min_severity,
since=since,
until=until,

    )).parsed
