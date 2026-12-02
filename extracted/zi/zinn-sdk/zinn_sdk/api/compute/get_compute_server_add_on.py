from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_compute_server_add_on_response_200 import GetComputeServerAddOnResponse200
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/add-on".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetComputeServerAddOnResponse200 | None:
    if response.status_code == 200:
        response_200 = GetComputeServerAddOnResponse200.from_dict(response.json())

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
) -> Response[Error | GetComputeServerAddOnResponse200]:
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
) -> Response[Error | GetComputeServerAddOnResponse200]:
    """The add-on this machine carries.

     ⭐ **Singular, and three verbs on one path**, because a machine carries exactly one add-on at a time
    — a partial unique index in the database says so. A `/add-ons` collection would imply a list the
    customer can grow and then refuse the second one.

    ⛔ Answers `200` with `data: null` for a bare machine, **never** `404`. "This machine has no add-on"
    is an answer; a 404 here would mean "no such machine", and a client cannot tell those apart from a
    status code alone. Requires `sites.view`.

    ⭐ **A failed last attempt is shown, not hidden** (`docs/1104` §7). A failed install leaves the
    machine bare, so `data` stays `null` — the machine can buy again — and `last_failure` carries that
    failed row (`state: failed`, the step in `install_step`, the reason in `message`) while it is the
    machine's NEWEST add-on row. A later purchase or cancel replaces it, and it is then `null`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetComputeServerAddOnResponse200]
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
) -> Error | GetComputeServerAddOnResponse200 | None:
    """The add-on this machine carries.

     ⭐ **Singular, and three verbs on one path**, because a machine carries exactly one add-on at a time
    — a partial unique index in the database says so. A `/add-ons` collection would imply a list the
    customer can grow and then refuse the second one.

    ⛔ Answers `200` with `data: null` for a bare machine, **never** `404`. "This machine has no add-on"
    is an answer; a 404 here would mean "no such machine", and a client cannot tell those apart from a
    status code alone. Requires `sites.view`.

    ⭐ **A failed last attempt is shown, not hidden** (`docs/1104` §7). A failed install leaves the
    machine bare, so `data` stays `null` — the machine can buy again — and `last_failure` carries that
    failed row (`state: failed`, the step in `install_step`, the reason in `message`) while it is the
    machine's NEWEST add-on row. A later purchase or cancel replaces it, and it is then `null`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetComputeServerAddOnResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetComputeServerAddOnResponse200]:
    """The add-on this machine carries.

     ⭐ **Singular, and three verbs on one path**, because a machine carries exactly one add-on at a time
    — a partial unique index in the database says so. A `/add-ons` collection would imply a list the
    customer can grow and then refuse the second one.

    ⛔ Answers `200` with `data: null` for a bare machine, **never** `404`. "This machine has no add-on"
    is an answer; a 404 here would mean "no such machine", and a client cannot tell those apart from a
    status code alone. Requires `sites.view`.

    ⭐ **A failed last attempt is shown, not hidden** (`docs/1104` §7). A failed install leaves the
    machine bare, so `data` stays `null` — the machine can buy again — and `last_failure` carries that
    failed row (`state: failed`, the step in `install_step`, the reason in `message`) while it is the
    machine's NEWEST add-on row. A later purchase or cancel replaces it, and it is then `null`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetComputeServerAddOnResponse200]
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
) -> Error | GetComputeServerAddOnResponse200 | None:
    """The add-on this machine carries.

     ⭐ **Singular, and three verbs on one path**, because a machine carries exactly one add-on at a time
    — a partial unique index in the database says so. A `/add-ons` collection would imply a list the
    customer can grow and then refuse the second one.

    ⛔ Answers `200` with `data: null` for a bare machine, **never** `404`. "This machine has no add-on"
    is an answer; a 404 here would mean "no such machine", and a client cannot tell those apart from a
    status code alone. Requires `sites.view`.

    ⭐ **A failed last attempt is shown, not hidden** (`docs/1104` §7). A failed install leaves the
    machine bare, so `data` stays `null` — the machine can buy again — and `last_failure` carries that
    failed row (`state: failed`, the step in `install_step`, the reason in `message`) while it is the
    machine's NEWEST add-on row. A later purchase or cancel replaces it, and it is then `null`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetComputeServerAddOnResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
