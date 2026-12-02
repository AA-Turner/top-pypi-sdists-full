from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_overage import ComputeServerOverage
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/overage".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerOverage | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerOverage.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerOverage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerOverage | Error]:
    """What this machine owes for bandwidth over its allowance this month.

     The traffic this machine has carried beyond its included allowance in the current metering period,
    what it has cost, what has already been paid, and the next threshold at which a charge is raised.
    Requires `sites.view`.

    Overage is charged **automatically at each threshold** rather than as one bill at the end of the
    month, so this is the screen that answers "why was my card charged". `charges` lists every threshold
    already raised for the period with what happened to it, including a decline — a decline is why a
    machine gets stopped, so it must be visible here rather than only in an email.

    `period` is the **provider's** metering month (`YYYY-MM`, UTC), not the subscription's billing
    period. The provider resets the counter it meters on at their month boundary, and the two disagree
    for anyone who bought mid-month; keying on the subscription's period would double-charge or free-
    ride on the first of every month.

    `last_known_at` is when a reading was last actually obtained. `null` beside a zero accrual means we
    have never had a number for this machine this period — **not** that it owes nothing — and a client
    must render that difference for the same reason it must not render an unknown usage gauge as `0%`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerOverage | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerOverage | Error | None:
    """What this machine owes for bandwidth over its allowance this month.

     The traffic this machine has carried beyond its included allowance in the current metering period,
    what it has cost, what has already been paid, and the next threshold at which a charge is raised.
    Requires `sites.view`.

    Overage is charged **automatically at each threshold** rather than as one bill at the end of the
    month, so this is the screen that answers "why was my card charged". `charges` lists every threshold
    already raised for the period with what happened to it, including a decline — a decline is why a
    machine gets stopped, so it must be visible here rather than only in an email.

    `period` is the **provider's** metering month (`YYYY-MM`, UTC), not the subscription's billing
    period. The provider resets the counter it meters on at their month boundary, and the two disagree
    for anyone who bought mid-month; keying on the subscription's period would double-charge or free-
    ride on the first of every month.

    `last_known_at` is when a reading was last actually obtained. `null` beside a zero accrual means we
    have never had a number for this machine this period — **not** that it owes nothing — and a client
    must render that difference for the same reason it must not render an unknown usage gauge as `0%`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerOverage | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerOverage | Error]:
    """What this machine owes for bandwidth over its allowance this month.

     The traffic this machine has carried beyond its included allowance in the current metering period,
    what it has cost, what has already been paid, and the next threshold at which a charge is raised.
    Requires `sites.view`.

    Overage is charged **automatically at each threshold** rather than as one bill at the end of the
    month, so this is the screen that answers "why was my card charged". `charges` lists every threshold
    already raised for the period with what happened to it, including a decline — a decline is why a
    machine gets stopped, so it must be visible here rather than only in an email.

    `period` is the **provider's** metering month (`YYYY-MM`, UTC), not the subscription's billing
    period. The provider resets the counter it meters on at their month boundary, and the two disagree
    for anyone who bought mid-month; keying on the subscription's period would double-charge or free-
    ride on the first of every month.

    `last_known_at` is when a reading was last actually obtained. `null` beside a zero accrual means we
    have never had a number for this machine this period — **not** that it owes nothing — and a client
    must render that difference for the same reason it must not render an unknown usage gauge as `0%`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerOverage | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerOverage | Error | None:
    """What this machine owes for bandwidth over its allowance this month.

     The traffic this machine has carried beyond its included allowance in the current metering period,
    what it has cost, what has already been paid, and the next threshold at which a charge is raised.
    Requires `sites.view`.

    Overage is charged **automatically at each threshold** rather than as one bill at the end of the
    month, so this is the screen that answers "why was my card charged". `charges` lists every threshold
    already raised for the period with what happened to it, including a decline — a decline is why a
    machine gets stopped, so it must be visible here rather than only in an email.

    `period` is the **provider's** metering month (`YYYY-MM`, UTC), not the subscription's billing
    period. The provider resets the counter it meters on at their month boundary, and the two disagree
    for anyone who bought mid-month; keying on the subscription's period would double-charge or free-
    ride on the first of every month.

    `last_known_at` is when a reading was last actually obtained. `null` beside a zero accrual means we
    have never had a number for this machine this period — **not** that it owes nothing — and a client
    must render that difference for the same reason it must not render an unknown usage gauge as `0%`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerOverage | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
