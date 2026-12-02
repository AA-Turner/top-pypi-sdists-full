from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_support_stats import AdminSupportStats
from ...models.error import Error
from ...models.get_admin_support_stats_days import GetAdminSupportStatsDays
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: GetAdminSupportStatsDays | Unset = GetAdminSupportStatsDays.VALUE_7,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_days: int | Unset = UNSET
    if not isinstance(days, Unset):
        json_days = days.value

    params["days"] = json_days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/support/stats",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSupportStats | Error | None:
    if response.status_code == 200:
        response_200 = AdminSupportStats.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminSupportStats | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminSupportStatsDays | Unset = GetAdminSupportStatsDays.VALUE_7,
) -> Response[AdminSupportStats | Error]:
    """Support stats — prevented by the AI, submitted, solved by AI, handed to staff.

     The admin support stats page (s1014 L39, V1 parity). `deflection.prevented` counts only answers the
    customer marked "That solved it"; `tickets.solved_by_ai` counts submitted tickets now solved or
    closed whose agent run ended FIXED / NO FIX NEEDED with no public reply from a person;
    `tickets.handed_to_staff` counts tickets handed over or answered by a person. Per day, per desk
    (channel), per product and per form surface. Staff only plus `tickets.view`.

    Args:
        days (GetAdminSupportStatsDays | Unset):  Default: GetAdminSupportStatsDays.VALUE_7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSupportStats | Error]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminSupportStatsDays | Unset = GetAdminSupportStatsDays.VALUE_7,
) -> AdminSupportStats | Error | None:
    """Support stats — prevented by the AI, submitted, solved by AI, handed to staff.

     The admin support stats page (s1014 L39, V1 parity). `deflection.prevented` counts only answers the
    customer marked "That solved it"; `tickets.solved_by_ai` counts submitted tickets now solved or
    closed whose agent run ended FIXED / NO FIX NEEDED with no public reply from a person;
    `tickets.handed_to_staff` counts tickets handed over or answered by a person. Per day, per desk
    (channel), per product and per form surface. Staff only plus `tickets.view`.

    Args:
        days (GetAdminSupportStatsDays | Unset):  Default: GetAdminSupportStatsDays.VALUE_7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSupportStats | Error
    """

    return sync_detailed(
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminSupportStatsDays | Unset = GetAdminSupportStatsDays.VALUE_7,
) -> Response[AdminSupportStats | Error]:
    """Support stats — prevented by the AI, submitted, solved by AI, handed to staff.

     The admin support stats page (s1014 L39, V1 parity). `deflection.prevented` counts only answers the
    customer marked "That solved it"; `tickets.solved_by_ai` counts submitted tickets now solved or
    closed whose agent run ended FIXED / NO FIX NEEDED with no public reply from a person;
    `tickets.handed_to_staff` counts tickets handed over or answered by a person. Per day, per desk
    (channel), per product and per form surface. Staff only plus `tickets.view`.

    Args:
        days (GetAdminSupportStatsDays | Unset):  Default: GetAdminSupportStatsDays.VALUE_7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSupportStats | Error]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminSupportStatsDays | Unset = GetAdminSupportStatsDays.VALUE_7,
) -> AdminSupportStats | Error | None:
    """Support stats — prevented by the AI, submitted, solved by AI, handed to staff.

     The admin support stats page (s1014 L39, V1 parity). `deflection.prevented` counts only answers the
    customer marked "That solved it"; `tickets.solved_by_ai` counts submitted tickets now solved or
    closed whose agent run ended FIXED / NO FIX NEEDED with no public reply from a person;
    `tickets.handed_to_staff` counts tickets handed over or answered by a person. Per day, per desk
    (channel), per product and per form surface. Staff only plus `tickets.view`.

    Args:
        days (GetAdminSupportStatsDays | Unset):  Default: GetAdminSupportStatsDays.VALUE_7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSupportStats | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
        )
    ).parsed
