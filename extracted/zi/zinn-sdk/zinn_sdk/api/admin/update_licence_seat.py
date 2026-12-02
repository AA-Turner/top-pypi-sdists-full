from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.licence_seat import LicenceSeat
from ...models.licence_seat_update import LicenceSeatUpdate
from ...types import Response


def _get_kwargs(
    seat_id: UUID,
    *,
    body: LicenceSeatUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/licence-seats/serials/{seat_id}".format(
            seat_id=quote(str(seat_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: LicenceSeatUpdate,
) -> Response[Error | LicenceSeat]:
    """Move one licence serial through its states (staff, audit-logged).

     The transition an operator performs most is `releasing` → `free`: confirming they have cleared the
    Locked IP and released the licence in LiteSpeed's Client Area. ⛔ That is a **human act at the
    vendor** which nothing in this system can observe (docs/47 §8), which is why `releasing` exists as a
    state instead of a retired box's serial simply returning to the pool — a serial we believe is free
    while it is still bound fails activation on the next box, silently, with that box reporting healthy.
    Moving a seat to `free` clears its worker and bound IP, because that is what the transition means.
    Requires staff + `fleet.manage`.

    Args:
        seat_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LicenceSeatUpdate): At least one field is required. Assigning a seat requires the
            `worker_id` it is assigned to; moving one to `free` clears its worker and bound IP,
            because "the Locked IP has been cleared at the vendor" is the entire meaning of that
            transition.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeat]
    """

    kwargs = _get_kwargs(
        seat_id=seat_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatUpdate,
) -> Error | LicenceSeat | None:
    """Move one licence serial through its states (staff, audit-logged).

     The transition an operator performs most is `releasing` → `free`: confirming they have cleared the
    Locked IP and released the licence in LiteSpeed's Client Area. ⛔ That is a **human act at the
    vendor** which nothing in this system can observe (docs/47 §8), which is why `releasing` exists as a
    state instead of a retired box's serial simply returning to the pool — a serial we believe is free
    while it is still bound fails activation on the next box, silently, with that box reporting healthy.
    Moving a seat to `free` clears its worker and bound IP, because that is what the transition means.
    Requires staff + `fleet.manage`.

    Args:
        seat_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LicenceSeatUpdate): At least one field is required. Assigning a seat requires the
            `worker_id` it is assigned to; moving one to `free` clears its worker and bound IP,
            because "the Locked IP has been cleared at the vendor" is the entire meaning of that
            transition.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeat
    """

    return sync_detailed(
        seat_id=seat_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatUpdate,
) -> Response[Error | LicenceSeat]:
    """Move one licence serial through its states (staff, audit-logged).

     The transition an operator performs most is `releasing` → `free`: confirming they have cleared the
    Locked IP and released the licence in LiteSpeed's Client Area. ⛔ That is a **human act at the
    vendor** which nothing in this system can observe (docs/47 §8), which is why `releasing` exists as a
    state instead of a retired box's serial simply returning to the pool — a serial we believe is free
    while it is still bound fails activation on the next box, silently, with that box reporting healthy.
    Moving a seat to `free` clears its worker and bound IP, because that is what the transition means.
    Requires staff + `fleet.manage`.

    Args:
        seat_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LicenceSeatUpdate): At least one field is required. Assigning a seat requires the
            `worker_id` it is assigned to; moving one to `free` clears its worker and bound IP,
            because "the Locked IP has been cleared at the vendor" is the entire meaning of that
            transition.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeat]
    """

    kwargs = _get_kwargs(
        seat_id=seat_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatUpdate,
) -> Error | LicenceSeat | None:
    """Move one licence serial through its states (staff, audit-logged).

     The transition an operator performs most is `releasing` → `free`: confirming they have cleared the
    Locked IP and released the licence in LiteSpeed's Client Area. ⛔ That is a **human act at the
    vendor** which nothing in this system can observe (docs/47 §8), which is why `releasing` exists as a
    state instead of a retired box's serial simply returning to the pool — a serial we believe is free
    while it is still bound fails activation on the next box, silently, with that box reporting healthy.
    Moving a seat to `free` clears its worker and bound IP, because that is what the transition means.
    Requires staff + `fleet.manage`.

    Args:
        seat_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LicenceSeatUpdate): At least one field is required. Assigning a seat requires the
            `worker_id` it is assigned to; moving one to `free` clears its worker and bound IP,
            because "the Locked IP has been cleared at the vendor" is the entire meaning of that
            transition.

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
            body=body,
        )
    ).parsed
