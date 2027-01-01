import datetime
from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_cursor import InvalidCursor
from ...models.invalid_request import InvalidRequest
from ...models.log_page import LogPage
from ...models.not_found import NotFound
from ...models.range_too_large import RangeTooLarge
from ...models.search_timeout import SearchTimeout
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    from_: datetime.datetime | Unset = UNSET,
    to: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    service: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    decision: str | Unset = UNSET,
    operation: str | Unset = UNSET,
    action: str | Unset = UNSET,
    resource_type: str | Unset = UNSET,
    resource_id: str | Unset = UNSET,
    subject: str | Unset = UNSET,
    principal_kind: str | Unset = UNSET,
    cred: str | Unset = UNSET,
    azp: str | Unset = UNSET,
    kn: str | Unset = UNSET,
    sid: str | Unset = UNSET,
    jkt: str | Unset = UNSET,
    grant_id: str | Unset = UNSET,
    ip: str | Unset = UNSET,
    decision_id: str | Unset = UNSET,
    outcome: str | Unset = UNSET,
    via: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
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

    params["q"] = q

    params["sort"] = sort

    params["service"] = service

    params["type"] = type_

    params["kind"] = kind

    params["decision"] = decision

    params["operation"] = operation

    params["action"] = action

    params["resourceType"] = resource_type

    params["resourceId"] = resource_id

    params["subject"] = subject

    params["principalKind"] = principal_kind

    params["cred"] = cred

    params["azp"] = azp

    params["kn"] = kn

    params["sid"] = sid

    params["jkt"] = jkt

    params["grantId"] = grant_id

    params["ip"] = ip

    params["decisionId"] = decision_id

    params["outcome"] = outcome

    params["via"] = via

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/logs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Forbidden
    | InvalidCursor
    | InvalidRequest
    | RangeTooLarge
    | LogPage
    | NotFound
    | SearchTimeout
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 200:
        response_200 = LogPage.from_dict(response.json())

        return response_200

    if response.status_code == 400:

        def _parse_response_400(data: object) -> InvalidCursor | InvalidRequest | RangeTooLarge:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_400_type_0 = InvalidRequest.from_dict(data)

                return response_400_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_400_type_1 = RangeTooLarge.from_dict(data)

                return response_400_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_400_type_2 = InvalidCursor.from_dict(data)

            return response_400_type_2

        response_400 = _parse_response_400(response.json())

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

    if response.status_code == 503:
        response_503 = SearchTimeout.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Forbidden
    | InvalidCursor
    | InvalidRequest
    | RangeTooLarge
    | LogPage
    | NotFound
    | SearchTimeout
    | ServerError
    | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.datetime | Unset = UNSET,
    to: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    service: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    decision: str | Unset = UNSET,
    operation: str | Unset = UNSET,
    action: str | Unset = UNSET,
    resource_type: str | Unset = UNSET,
    resource_id: str | Unset = UNSET,
    subject: str | Unset = UNSET,
    principal_kind: str | Unset = UNSET,
    cred: str | Unset = UNSET,
    azp: str | Unset = UNSET,
    kn: str | Unset = UNSET,
    sid: str | Unset = UNSET,
    jkt: str | Unset = UNSET,
    grant_id: str | Unset = UNSET,
    ip: str | Unset = UNSET,
    decision_id: str | Unset = UNSET,
    outcome: str | Unset = UNSET,
    via: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[
    Forbidden
    | InvalidCursor
    | InvalidRequest
    | RangeTooLarge
    | LogPage
    | NotFound
    | SearchTimeout
    | ServerError
    | Unauthorized
]:
    """Searches the org's logs, a page at a time: ask for the next one with
    `nextCursor`, until it is absent. The first page runs the search (a few
    seconds); the next ones read its results, for a day. What a search costs
    is the days it reads: narrow `from` and `to` first.

    Args:
        from_ (datetime.datetime | Unset):
        to (datetime.datetime | Unset):
        q (str | Unset):
        sort (str | Unset): Up to three fields, comma-separated, each descending with a leading
            `-`
            (`service,-at`): then, always, the newest first.
        service (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        type_ (str | Unset):
        kind (str | Unset):
        decision (str | Unset):
        operation (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        action (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        resource_type (str | Unset): Values of one filter, comma-separated: any of them matches
            (at most 20).
        resource_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        subject (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        principal_kind (str | Unset): Values of one filter, comma-separated: any of them matches
            (at most 20).
        cred (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        azp (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        kn (str | Unset): Values of one filter, comma-separated: any of them matches (at most 20).
        sid (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        jkt (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        grant_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        ip (str | Unset): Values of one filter, comma-separated: any of them matches (at most 20).
        decision_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        outcome (str | Unset):
        via (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidCursor | InvalidRequest | RangeTooLarge | LogPage | NotFound | SearchTimeout | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
        q=q,
        sort=sort,
        service=service,
        type_=type_,
        kind=kind,
        decision=decision,
        operation=operation,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        subject=subject,
        principal_kind=principal_kind,
        cred=cred,
        azp=azp,
        kn=kn,
        sid=sid,
        jkt=jkt,
        grant_id=grant_id,
        ip=ip,
        decision_id=decision_id,
        outcome=outcome,
        via=via,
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
    from_: datetime.datetime | Unset = UNSET,
    to: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    service: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    decision: str | Unset = UNSET,
    operation: str | Unset = UNSET,
    action: str | Unset = UNSET,
    resource_type: str | Unset = UNSET,
    resource_id: str | Unset = UNSET,
    subject: str | Unset = UNSET,
    principal_kind: str | Unset = UNSET,
    cred: str | Unset = UNSET,
    azp: str | Unset = UNSET,
    kn: str | Unset = UNSET,
    sid: str | Unset = UNSET,
    jkt: str | Unset = UNSET,
    grant_id: str | Unset = UNSET,
    ip: str | Unset = UNSET,
    decision_id: str | Unset = UNSET,
    outcome: str | Unset = UNSET,
    via: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> (
    Forbidden
    | InvalidCursor
    | InvalidRequest
    | RangeTooLarge
    | LogPage
    | NotFound
    | SearchTimeout
    | ServerError
    | Unauthorized
    | None
):
    """Searches the org's logs, a page at a time: ask for the next one with
    `nextCursor`, until it is absent. The first page runs the search (a few
    seconds); the next ones read its results, for a day. What a search costs
    is the days it reads: narrow `from` and `to` first.

    Args:
        from_ (datetime.datetime | Unset):
        to (datetime.datetime | Unset):
        q (str | Unset):
        sort (str | Unset): Up to three fields, comma-separated, each descending with a leading
            `-`
            (`service,-at`): then, always, the newest first.
        service (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        type_ (str | Unset):
        kind (str | Unset):
        decision (str | Unset):
        operation (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        action (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        resource_type (str | Unset): Values of one filter, comma-separated: any of them matches
            (at most 20).
        resource_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        subject (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        principal_kind (str | Unset): Values of one filter, comma-separated: any of them matches
            (at most 20).
        cred (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        azp (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        kn (str | Unset): Values of one filter, comma-separated: any of them matches (at most 20).
        sid (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        jkt (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        grant_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        ip (str | Unset): Values of one filter, comma-separated: any of them matches (at most 20).
        decision_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        outcome (str | Unset):
        via (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidCursor | InvalidRequest | RangeTooLarge | LogPage | NotFound | SearchTimeout | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        from_=from_,
        to=to,
        q=q,
        sort=sort,
        service=service,
        type_=type_,
        kind=kind,
        decision=decision,
        operation=operation,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        subject=subject,
        principal_kind=principal_kind,
        cred=cred,
        azp=azp,
        kn=kn,
        sid=sid,
        jkt=jkt,
        grant_id=grant_id,
        ip=ip,
        decision_id=decision_id,
        outcome=outcome,
        via=via,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.datetime | Unset = UNSET,
    to: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    service: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    decision: str | Unset = UNSET,
    operation: str | Unset = UNSET,
    action: str | Unset = UNSET,
    resource_type: str | Unset = UNSET,
    resource_id: str | Unset = UNSET,
    subject: str | Unset = UNSET,
    principal_kind: str | Unset = UNSET,
    cred: str | Unset = UNSET,
    azp: str | Unset = UNSET,
    kn: str | Unset = UNSET,
    sid: str | Unset = UNSET,
    jkt: str | Unset = UNSET,
    grant_id: str | Unset = UNSET,
    ip: str | Unset = UNSET,
    decision_id: str | Unset = UNSET,
    outcome: str | Unset = UNSET,
    via: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[
    Forbidden
    | InvalidCursor
    | InvalidRequest
    | RangeTooLarge
    | LogPage
    | NotFound
    | SearchTimeout
    | ServerError
    | Unauthorized
]:
    """Searches the org's logs, a page at a time: ask for the next one with
    `nextCursor`, until it is absent. The first page runs the search (a few
    seconds); the next ones read its results, for a day. What a search costs
    is the days it reads: narrow `from` and `to` first.

    Args:
        from_ (datetime.datetime | Unset):
        to (datetime.datetime | Unset):
        q (str | Unset):
        sort (str | Unset): Up to three fields, comma-separated, each descending with a leading
            `-`
            (`service,-at`): then, always, the newest first.
        service (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        type_ (str | Unset):
        kind (str | Unset):
        decision (str | Unset):
        operation (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        action (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        resource_type (str | Unset): Values of one filter, comma-separated: any of them matches
            (at most 20).
        resource_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        subject (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        principal_kind (str | Unset): Values of one filter, comma-separated: any of them matches
            (at most 20).
        cred (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        azp (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        kn (str | Unset): Values of one filter, comma-separated: any of them matches (at most 20).
        sid (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        jkt (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        grant_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        ip (str | Unset): Values of one filter, comma-separated: any of them matches (at most 20).
        decision_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        outcome (str | Unset):
        via (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidCursor | InvalidRequest | RangeTooLarge | LogPage | NotFound | SearchTimeout | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
        q=q,
        sort=sort,
        service=service,
        type_=type_,
        kind=kind,
        decision=decision,
        operation=operation,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        subject=subject,
        principal_kind=principal_kind,
        cred=cred,
        azp=azp,
        kn=kn,
        sid=sid,
        jkt=jkt,
        grant_id=grant_id,
        ip=ip,
        decision_id=decision_id,
        outcome=outcome,
        via=via,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.datetime | Unset = UNSET,
    to: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    service: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    kind: str | Unset = UNSET,
    decision: str | Unset = UNSET,
    operation: str | Unset = UNSET,
    action: str | Unset = UNSET,
    resource_type: str | Unset = UNSET,
    resource_id: str | Unset = UNSET,
    subject: str | Unset = UNSET,
    principal_kind: str | Unset = UNSET,
    cred: str | Unset = UNSET,
    azp: str | Unset = UNSET,
    kn: str | Unset = UNSET,
    sid: str | Unset = UNSET,
    jkt: str | Unset = UNSET,
    grant_id: str | Unset = UNSET,
    ip: str | Unset = UNSET,
    decision_id: str | Unset = UNSET,
    outcome: str | Unset = UNSET,
    via: str | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> (
    Forbidden
    | InvalidCursor
    | InvalidRequest
    | RangeTooLarge
    | LogPage
    | NotFound
    | SearchTimeout
    | ServerError
    | Unauthorized
    | None
):
    """Searches the org's logs, a page at a time: ask for the next one with
    `nextCursor`, until it is absent. The first page runs the search (a few
    seconds); the next ones read its results, for a day. What a search costs
    is the days it reads: narrow `from` and `to` first.

    Args:
        from_ (datetime.datetime | Unset):
        to (datetime.datetime | Unset):
        q (str | Unset):
        sort (str | Unset): Up to three fields, comma-separated, each descending with a leading
            `-`
            (`service,-at`): then, always, the newest first.
        service (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        type_ (str | Unset):
        kind (str | Unset):
        decision (str | Unset):
        operation (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        action (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        resource_type (str | Unset): Values of one filter, comma-separated: any of them matches
            (at most 20).
        resource_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        subject (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        principal_kind (str | Unset): Values of one filter, comma-separated: any of them matches
            (at most 20).
        cred (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        azp (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        kn (str | Unset): Values of one filter, comma-separated: any of them matches (at most 20).
        sid (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        jkt (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        grant_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        ip (str | Unset): Values of one filter, comma-separated: any of them matches (at most 20).
        decision_id (str | Unset): Values of one filter, comma-separated: any of them matches (at
            most 20).
        outcome (str | Unset):
        via (str | Unset): Values of one filter, comma-separated: any of them matches (at most
            20).
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidCursor | InvalidRequest | RangeTooLarge | LogPage | NotFound | SearchTimeout | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            from_=from_,
            to=to,
            q=q,
            sort=sort,
            service=service,
            type_=type_,
            kind=kind,
            decision=decision,
            operation=operation,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            subject=subject,
            principal_kind=principal_kind,
            cred=cred,
            azp=azp,
            kn=kn,
            sid=sid,
            jkt=jkt,
            grant_id=grant_id,
            ip=ip,
            decision_id=decision_id,
            outcome=outcome,
            via=via,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
