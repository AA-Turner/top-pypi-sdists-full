from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.shared_agency_board_detail import SharedAgencyBoardDetail
from ...types import Response


def _get_kwargs(
    board_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/client/boards/{board_id}".format(
            board_id=quote(str(board_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SharedAgencyBoardDetail | None:
    if response.status_code == 200:
        response_200 = SharedAgencyBoardDetail.from_dict(response.json())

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
) -> Response[Error | SharedAgencyBoardDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SharedAgencyBoardDetail]:
    """The client's view of one board.

     Returns **only** what the agency shared: columns marked client-visible, cards that are client-
    visible **and** sit in such a column, client-visible comments and attachments on those cards, and
    every question asked on them.

    ⛔ Anything not shared is absent from the response, not merely hidden in the UI. The payload is built
    by a hand-written projection with a test pinning its exact field set — it carries no assignee, no
    author identity beyond "from the client or not", no internal ids and no WIP limits.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SharedAgencyBoardDetail]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SharedAgencyBoardDetail | None:
    """The client's view of one board.

     Returns **only** what the agency shared: columns marked client-visible, cards that are client-
    visible **and** sit in such a column, client-visible comments and attachments on those cards, and
    every question asked on them.

    ⛔ Anything not shared is absent from the response, not merely hidden in the UI. The payload is built
    by a hand-written projection with a test pinning its exact field set — it carries no assignee, no
    author identity beyond "from the client or not", no internal ids and no WIP limits.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SharedAgencyBoardDetail
    """

    return sync_detailed(
        board_id=board_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SharedAgencyBoardDetail]:
    """The client's view of one board.

     Returns **only** what the agency shared: columns marked client-visible, cards that are client-
    visible **and** sit in such a column, client-visible comments and attachments on those cards, and
    every question asked on them.

    ⛔ Anything not shared is absent from the response, not merely hidden in the UI. The payload is built
    by a hand-written projection with a test pinning its exact field set — it carries no assignee, no
    author identity beyond "from the client or not", no internal ids and no WIP limits.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SharedAgencyBoardDetail]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SharedAgencyBoardDetail | None:
    """The client's view of one board.

     Returns **only** what the agency shared: columns marked client-visible, cards that are client-
    visible **and** sit in such a column, client-visible comments and attachments on those cards, and
    every question asked on them.

    ⛔ Anything not shared is absent from the response, not merely hidden in the UI. The payload is built
    by a hand-written projection with a test pinning its exact field set — it carries no assignee, no
    author identity beyond "from the client or not", no internal ids and no WIP limits.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SharedAgencyBoardDetail
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
        )
    ).parsed
