from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_automation_rule import BoardAutomationRule
from ...models.board_automation_rule_write import BoardAutomationRuleWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    rule_id: UUID,
    *,
    body: BoardAutomationRuleWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/agency/boards/{board_id}/automations/{rule_id}".format(
            board_id=quote(str(board_id), safe=""),
            rule_id=quote(str(rule_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardAutomationRule | Error | None:
    if response.status_code == 200:
        response_200 = BoardAutomationRule.from_dict(response.json())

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
) -> Response[BoardAutomationRule | Error]:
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
    body: BoardAutomationRuleWrite,
) -> Response[BoardAutomationRule | Error]:
    """Change a rule, or pause and resume it.

     The WHOLE rule is re-validated, not just the changed fields — a change to the trigger alone can
    invalidate an action that was fine before it.

    ⛔ `suspended` is not settable. That status means *we* paused the rule after repeated failure and
    carries a reason the customer has not read; letting it be written would make our decision
    indistinguishable from theirs. Re-enabling a suspended rule clears its failure count.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardAutomationRuleWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardAutomationRule | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        rule_id=rule_id,
        body=body,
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
    body: BoardAutomationRuleWrite,
) -> BoardAutomationRule | Error | None:
    """Change a rule, or pause and resume it.

     The WHOLE rule is re-validated, not just the changed fields — a change to the trigger alone can
    invalidate an action that was fine before it.

    ⛔ `suspended` is not settable. That status means *we* paused the rule after repeated failure and
    carries a reason the customer has not read; letting it be written would make our decision
    indistinguishable from theirs. Re-enabling a suspended rule clears its failure count.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardAutomationRuleWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardAutomationRule | Error
    """

    return sync_detailed(
        board_id=board_id,
        rule_id=rule_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardAutomationRuleWrite,
) -> Response[BoardAutomationRule | Error]:
    """Change a rule, or pause and resume it.

     The WHOLE rule is re-validated, not just the changed fields — a change to the trigger alone can
    invalidate an action that was fine before it.

    ⛔ `suspended` is not settable. That status means *we* paused the rule after repeated failure and
    carries a reason the customer has not read; letting it be written would make our decision
    indistinguishable from theirs. Re-enabling a suspended rule clears its failure count.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardAutomationRuleWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardAutomationRule | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        rule_id=rule_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardAutomationRuleWrite,
) -> BoardAutomationRule | Error | None:
    """Change a rule, or pause and resume it.

     The WHOLE rule is re-validated, not just the changed fields — a change to the trigger alone can
    invalidate an action that was fine before it.

    ⛔ `suspended` is not settable. That status means *we* paused the rule after repeated failure and
    carries a reason the customer has not read; letting it be written would make our decision
    indistinguishable from theirs. Re-enabling a suspended rule clears its failure count.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        rule_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardAutomationRuleWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardAutomationRule | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            rule_id=rule_id,
            client=client,
            body=body,
        )
    ).parsed
