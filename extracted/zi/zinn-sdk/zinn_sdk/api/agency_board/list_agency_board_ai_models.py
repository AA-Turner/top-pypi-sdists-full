from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_ai_models import AgencyBoardAiModels
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/boards/{board_id}/ai/models".format(
            board_id=quote(str(board_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardAiModels | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardAiModels.from_dict(response.json())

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
) -> Response[AgencyBoardAiModels | Error]:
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
) -> Response[AgencyBoardAiModels | Error]:
    """The models this org may choose from, cheapest first.

     Computed per org, never a constant. On the customer's **own** provider key it is every
    model we have verified for that provider; on **Zinn® credits** it is only the models we
    can price, because an unpriced model would be given away.

    `reason` says which constraint produced the list — including when it is empty, so an
    empty picker is distinguishable from one that failed to look.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardAiModels | Error]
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
) -> AgencyBoardAiModels | Error | None:
    """The models this org may choose from, cheapest first.

     Computed per org, never a constant. On the customer's **own** provider key it is every
    model we have verified for that provider; on **Zinn® credits** it is only the models we
    can price, because an unpriced model would be given away.

    `reason` says which constraint produced the list — including when it is empty, so an
    empty picker is distinguishable from one that failed to look.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardAiModels | Error
    """

    return sync_detailed(
        board_id=board_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgencyBoardAiModels | Error]:
    """The models this org may choose from, cheapest first.

     Computed per org, never a constant. On the customer's **own** provider key it is every
    model we have verified for that provider; on **Zinn® credits** it is only the models we
    can price, because an unpriced model would be given away.

    `reason` says which constraint produced the list — including when it is empty, so an
    empty picker is distinguishable from one that failed to look.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardAiModels | Error]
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
) -> AgencyBoardAiModels | Error | None:
    """The models this org may choose from, cheapest first.

     Computed per org, never a constant. On the customer's **own** provider key it is every
    model we have verified for that provider; on **Zinn® credits** it is only the models we
    can price, because an unpriced model would be given away.

    `reason` says which constraint produced the list — including when it is empty, so an
    empty picker is distinguishable from one that failed to look.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardAiModels | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
        )
    ).parsed
