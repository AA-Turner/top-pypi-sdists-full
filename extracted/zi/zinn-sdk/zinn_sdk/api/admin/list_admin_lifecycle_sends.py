import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_lifecycle_send_page import AdminLifecycleSendPage
from ...models.error import Error
from ...models.list_admin_lifecycle_sends_outcome import ListAdminLifecycleSendsOutcome
from ...models.list_admin_lifecycle_sends_sequence import ListAdminLifecycleSendsSequence
from ...models.list_admin_lifecycle_sends_source import ListAdminLifecycleSendsSource
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    sequence: ListAdminLifecycleSendsSequence | Unset = UNSET,
    step: int | Unset = UNSET,
    outcome: ListAdminLifecycleSendsOutcome | Unset = UNSET,
    clicked: bool | Unset = UNSET,
    source: ListAdminLifecycleSendsSource | Unset = UNSET,
    q: str | Unset = UNSET,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    include_tests: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_sequence: str | Unset = UNSET
    if not isinstance(sequence, Unset):
        json_sequence = sequence.value

    params["sequence"] = json_sequence

    params["step"] = step

    json_outcome: str | Unset = UNSET
    if not isinstance(outcome, Unset):
        json_outcome = outcome.value

    params["outcome"] = json_outcome

    params["clicked"] = clicked

    json_source: str | Unset = UNSET
    if not isinstance(source, Unset):
        json_source = source.value

    params["source"] = json_source

    params["q"] = q

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    params["include_tests"] = include_tests

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/lifecycle/sends",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminLifecycleSendPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminLifecycleSendPage.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminLifecycleSendPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    sequence: ListAdminLifecycleSendsSequence | Unset = UNSET,
    step: int | Unset = UNSET,
    outcome: ListAdminLifecycleSendsOutcome | Unset = UNSET,
    clicked: bool | Unset = UNSET,
    source: ListAdminLifecycleSendsSource | Unset = UNSET,
    q: str | Unset = UNSET,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    include_tests: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminLifecycleSendPage | Error]:
    """What was sent to whom — one row per send, each with its recipients and outcome.

     Newest first. Each send names the org, the sequence and step, the promoted product and the page its
    button opens, when it was claimed, the first open the mail provider reported, the first press of its
    button, and the outcome credited to it (a trial or purchase within 14 days). Each recipient row is
    the notification layer's own record — the address, the language it was rendered in, its delivery
    status and whether that person has since unsubscribed. `q` matches an org name, an org id or a
    recipient address. Requires staff + `campaigns.view`.

    Args:
        sequence (ListAdminLifecycleSendsSequence | Unset):
        step (int | Unset):
        outcome (ListAdminLifecycleSendsOutcome | Unset):
        clicked (bool | Unset):
        source (ListAdminLifecycleSendsSource | Unset):
        q (str | Unset):
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        include_tests (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLifecycleSendPage | Error]
    """

    kwargs = _get_kwargs(
        sequence=sequence,
        step=step,
        outcome=outcome,
        clicked=clicked,
        source=source,
        q=q,
        since=since,
        until=until,
        include_tests=include_tests,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    sequence: ListAdminLifecycleSendsSequence | Unset = UNSET,
    step: int | Unset = UNSET,
    outcome: ListAdminLifecycleSendsOutcome | Unset = UNSET,
    clicked: bool | Unset = UNSET,
    source: ListAdminLifecycleSendsSource | Unset = UNSET,
    q: str | Unset = UNSET,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    include_tests: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminLifecycleSendPage | Error | None:
    """What was sent to whom — one row per send, each with its recipients and outcome.

     Newest first. Each send names the org, the sequence and step, the promoted product and the page its
    button opens, when it was claimed, the first open the mail provider reported, the first press of its
    button, and the outcome credited to it (a trial or purchase within 14 days). Each recipient row is
    the notification layer's own record — the address, the language it was rendered in, its delivery
    status and whether that person has since unsubscribed. `q` matches an org name, an org id or a
    recipient address. Requires staff + `campaigns.view`.

    Args:
        sequence (ListAdminLifecycleSendsSequence | Unset):
        step (int | Unset):
        outcome (ListAdminLifecycleSendsOutcome | Unset):
        clicked (bool | Unset):
        source (ListAdminLifecycleSendsSource | Unset):
        q (str | Unset):
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        include_tests (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLifecycleSendPage | Error
    """

    return sync_detailed(
        client=client,
        sequence=sequence,
        step=step,
        outcome=outcome,
        clicked=clicked,
        source=source,
        q=q,
        since=since,
        until=until,
        include_tests=include_tests,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    sequence: ListAdminLifecycleSendsSequence | Unset = UNSET,
    step: int | Unset = UNSET,
    outcome: ListAdminLifecycleSendsOutcome | Unset = UNSET,
    clicked: bool | Unset = UNSET,
    source: ListAdminLifecycleSendsSource | Unset = UNSET,
    q: str | Unset = UNSET,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    include_tests: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminLifecycleSendPage | Error]:
    """What was sent to whom — one row per send, each with its recipients and outcome.

     Newest first. Each send names the org, the sequence and step, the promoted product and the page its
    button opens, when it was claimed, the first open the mail provider reported, the first press of its
    button, and the outcome credited to it (a trial or purchase within 14 days). Each recipient row is
    the notification layer's own record — the address, the language it was rendered in, its delivery
    status and whether that person has since unsubscribed. `q` matches an org name, an org id or a
    recipient address. Requires staff + `campaigns.view`.

    Args:
        sequence (ListAdminLifecycleSendsSequence | Unset):
        step (int | Unset):
        outcome (ListAdminLifecycleSendsOutcome | Unset):
        clicked (bool | Unset):
        source (ListAdminLifecycleSendsSource | Unset):
        q (str | Unset):
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        include_tests (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLifecycleSendPage | Error]
    """

    kwargs = _get_kwargs(
        sequence=sequence,
        step=step,
        outcome=outcome,
        clicked=clicked,
        source=source,
        q=q,
        since=since,
        until=until,
        include_tests=include_tests,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    sequence: ListAdminLifecycleSendsSequence | Unset = UNSET,
    step: int | Unset = UNSET,
    outcome: ListAdminLifecycleSendsOutcome | Unset = UNSET,
    clicked: bool | Unset = UNSET,
    source: ListAdminLifecycleSendsSource | Unset = UNSET,
    q: str | Unset = UNSET,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    include_tests: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminLifecycleSendPage | Error | None:
    """What was sent to whom — one row per send, each with its recipients and outcome.

     Newest first. Each send names the org, the sequence and step, the promoted product and the page its
    button opens, when it was claimed, the first open the mail provider reported, the first press of its
    button, and the outcome credited to it (a trial or purchase within 14 days). Each recipient row is
    the notification layer's own record — the address, the language it was rendered in, its delivery
    status and whether that person has since unsubscribed. `q` matches an org name, an org id or a
    recipient address. Requires staff + `campaigns.view`.

    Args:
        sequence (ListAdminLifecycleSendsSequence | Unset):
        step (int | Unset):
        outcome (ListAdminLifecycleSendsOutcome | Unset):
        clicked (bool | Unset):
        source (ListAdminLifecycleSendsSource | Unset):
        q (str | Unset):
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        include_tests (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLifecycleSendPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            sequence=sequence,
            step=step,
            outcome=outcome,
            clicked=clicked,
            source=source,
            q=q,
            since=since,
            until=until,
            include_tests=include_tests,
            limit=limit,
            offset=offset,
        )
    ).parsed
