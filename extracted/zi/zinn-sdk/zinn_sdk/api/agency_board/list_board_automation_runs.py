from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_automation_run_page import BoardAutomationRunPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    board_id: UUID,
    rule_id: UUID,
    *,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/boards/{board_id}/automations/{rule_id}/runs".format(
            board_id=quote(str(board_id), safe=""),
            rule_id=quote(str(rule_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardAutomationRunPage | Error | None:
    if response.status_code == 200:
        response_200 = BoardAutomationRunPage.from_dict(response.json())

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
) -> Response[BoardAutomationRunPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[BoardAutomationRunPage | Error]:
    """Every time this rule was considered — and why it did or did not fire.

     A row is written whenever the rule was **considered**, not only when it fired, and each carries the
    result of every condition with the value it actually saw.

    ⛔ That is the whole point of the endpoint. A rule that does not fire otherwise leaves the customer
    with an absence, which is indistinguishable from "the trigger never happened", from "it is disabled"
    and from "the platform is down".

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardAutomationRunPage | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        rule_id=rule_id,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> BoardAutomationRunPage | Error | None:
    """Every time this rule was considered — and why it did or did not fire.

     A row is written whenever the rule was **considered**, not only when it fired, and each carries the
    result of every condition with the value it actually saw.

    ⛔ That is the whole point of the endpoint. A rule that does not fire otherwise leaves the customer
    with an absence, which is indistinguishable from "the trigger never happened", from "it is disabled"
    and from "the platform is down".

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardAutomationRunPage | Error
    """

    return sync_detailed(
        board_id=board_id,
        rule_id=rule_id,
        client=client,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[BoardAutomationRunPage | Error]:
    """Every time this rule was considered — and why it did or did not fire.

     A row is written whenever the rule was **considered**, not only when it fired, and each carries the
    result of every condition with the value it actually saw.

    ⛔ That is the whole point of the endpoint. A rule that does not fire otherwise leaves the customer
    with an absence, which is indistinguishable from "the trigger never happened", from "it is disabled"
    and from "the platform is down".

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardAutomationRunPage | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        rule_id=rule_id,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> BoardAutomationRunPage | Error | None:
    """Every time this rule was considered — and why it did or did not fire.

     A row is written whenever the rule was **considered**, not only when it fired, and each carries the
    result of every condition with the value it actually saw.

    ⛔ That is the whole point of the endpoint. A rule that does not fire otherwise leaves the customer
    with an absence, which is indistinguishable from "the trigger never happened", from "it is disabled"
    and from "the platform is down".

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardAutomationRunPage | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            rule_id=rule_id,
            client=client,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
