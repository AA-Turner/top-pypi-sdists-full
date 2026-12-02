from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.licence_seat import LicenceSeat
from ...types import Response


def _get_kwargs(
    seat_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/licence-seats/serials/{seat_id}".format(
            seat_id=quote(str(seat_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LicenceSeat | None:
    if response.status_code == 200:
        response_200 = LicenceSeat.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LicenceSeat]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LicenceSeat]:
    """Retire a licence serial (staff, audit-logged).

     Marks the serial `retired`, which is terminal and stops it counting towards `seats_owned`. ⛔ **Not a
    row deletion** — the record of which licence was on which box is the audit trail. Refused with a
    `409` while the serial is `assigned`: retiring it would leave a live box recorded as licensed by a
    seat we no longer count, so the pool would read healthier than the fleet is. Requires staff +
    `fleet.manage`.

    Args:
        seat_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeat]
    """

    kwargs = _get_kwargs(
        seat_id=seat_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | LicenceSeat | None:
    """Retire a licence serial (staff, audit-logged).

     Marks the serial `retired`, which is terminal and stops it counting towards `seats_owned`. ⛔ **Not a
    row deletion** — the record of which licence was on which box is the audit trail. Refused with a
    `409` while the serial is `assigned`: retiring it would leave a live box recorded as licensed by a
    seat we no longer count, so the pool would read healthier than the fleet is. Requires staff +
    `fleet.manage`.

    Args:
        seat_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeat
    """

    return sync_detailed(
        seat_id=seat_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LicenceSeat]:
    """Retire a licence serial (staff, audit-logged).

     Marks the serial `retired`, which is terminal and stops it counting towards `seats_owned`. ⛔ **Not a
    row deletion** — the record of which licence was on which box is the audit trail. Refused with a
    `409` while the serial is `assigned`: retiring it would leave a live box recorded as licensed by a
    seat we no longer count, so the pool would read healthier than the fleet is. Requires staff +
    `fleet.manage`.

    Args:
        seat_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeat]
    """

    kwargs = _get_kwargs(
        seat_id=seat_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | LicenceSeat | None:
    """Retire a licence serial (staff, audit-logged).

     Marks the serial `retired`, which is terminal and stops it counting towards `seats_owned`. ⛔ **Not a
    row deletion** — the record of which licence was on which box is the audit trail. Refused with a
    `409` while the serial is `assigned`: retiring it would leave a live box recorded as licensed by a
    seat we no longer count, so the pool would read healthier than the fleet is. Requires staff +
    `fleet.manage`.

    Args:
        seat_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeat
    """

    return (
        await asyncio_detailed(
            seat_id=seat_id,
            client=client,
        )
    ).parsed
