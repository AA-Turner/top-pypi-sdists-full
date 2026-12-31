from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_app import ContainerApp
from ...models.container_app_create import ContainerAppCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ContainerAppCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerApp | Error | None:
    if response.status_code == 201:
        response_201 = ContainerApp.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerApp | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerAppCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[ContainerApp | Error]:
    """Create a container app (nothing runs until its first deploy).

     Gated on `hosting.deploy.manage`. Refused with `403 NOT_OPEN` while container hosting is off for the
    account, `409 TOO_MANY` at the per-organisation ceiling, `400 INVALID` for an unsafe setting (a port
    below 1024, a reserved variable name, a bad domain) and `400 UNKNOWN_PLAN`, and `402 NEEDS_PLAN`
    without a free paid `container_hosting` plan of that size (one app per subscription; staff pilot
    organisations excepted). One free app per account: a second app on the $0 `ctr_free` plan is refused
    with `409 free_one` (upgrade the free app, or create the new app on a paid plan). One free app per
    PERSON: when another account with the same mailbox, browser or address took the free app, a free app
    is refused with `409 free_person` (import, starter launch and trial claim refuse alike). When
    switched on, the first build of a free app whose code owner already has a free app on another
    account of the same person is refused with `409 free_code_owner`. A free app is also refused with
    `409 free_ip_limit` once accounts that signed up from the same IP hold 3 live free apps (30 days; a
    paid plan is never limited). The app gets a unique `slug` and the address `host`. The same request
    sent again by the same person within 60 seconds (its answer was lost) answers `201` with the app it
    already made and creates nothing; with the same `Idempotency-Key` that holds for 24 hours.
    `location` picks where it runs, on every plan. A location that cannot take the plan is refused with
    `400 LOCATION_FULL`, `LOCATION_TOO_BIG`, `LOCATION_CLOSED` or `LOCATION_UNKNOWN`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ContainerAppCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerApp | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerAppCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> ContainerApp | Error | None:
    """Create a container app (nothing runs until its first deploy).

     Gated on `hosting.deploy.manage`. Refused with `403 NOT_OPEN` while container hosting is off for the
    account, `409 TOO_MANY` at the per-organisation ceiling, `400 INVALID` for an unsafe setting (a port
    below 1024, a reserved variable name, a bad domain) and `400 UNKNOWN_PLAN`, and `402 NEEDS_PLAN`
    without a free paid `container_hosting` plan of that size (one app per subscription; staff pilot
    organisations excepted). One free app per account: a second app on the $0 `ctr_free` plan is refused
    with `409 free_one` (upgrade the free app, or create the new app on a paid plan). One free app per
    PERSON: when another account with the same mailbox, browser or address took the free app, a free app
    is refused with `409 free_person` (import, starter launch and trial claim refuse alike). When
    switched on, the first build of a free app whose code owner already has a free app on another
    account of the same person is refused with `409 free_code_owner`. A free app is also refused with
    `409 free_ip_limit` once accounts that signed up from the same IP hold 3 live free apps (30 days; a
    paid plan is never limited). The app gets a unique `slug` and the address `host`. The same request
    sent again by the same person within 60 seconds (its answer was lost) answers `201` with the app it
    already made and creates nothing; with the same `Idempotency-Key` that holds for 24 hours.
    `location` picks where it runs, on every plan. A location that cannot take the plan is refused with
    `400 LOCATION_FULL`, `LOCATION_TOO_BIG`, `LOCATION_CLOSED` or `LOCATION_UNKNOWN`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ContainerAppCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerApp | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerAppCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[ContainerApp | Error]:
    """Create a container app (nothing runs until its first deploy).

     Gated on `hosting.deploy.manage`. Refused with `403 NOT_OPEN` while container hosting is off for the
    account, `409 TOO_MANY` at the per-organisation ceiling, `400 INVALID` for an unsafe setting (a port
    below 1024, a reserved variable name, a bad domain) and `400 UNKNOWN_PLAN`, and `402 NEEDS_PLAN`
    without a free paid `container_hosting` plan of that size (one app per subscription; staff pilot
    organisations excepted). One free app per account: a second app on the $0 `ctr_free` plan is refused
    with `409 free_one` (upgrade the free app, or create the new app on a paid plan). One free app per
    PERSON: when another account with the same mailbox, browser or address took the free app, a free app
    is refused with `409 free_person` (import, starter launch and trial claim refuse alike). When
    switched on, the first build of a free app whose code owner already has a free app on another
    account of the same person is refused with `409 free_code_owner`. A free app is also refused with
    `409 free_ip_limit` once accounts that signed up from the same IP hold 3 live free apps (30 days; a
    paid plan is never limited). The app gets a unique `slug` and the address `host`. The same request
    sent again by the same person within 60 seconds (its answer was lost) answers `201` with the app it
    already made and creates nothing; with the same `Idempotency-Key` that holds for 24 hours.
    `location` picks where it runs, on every plan. A location that cannot take the plan is refused with
    `400 LOCATION_FULL`, `LOCATION_TOO_BIG`, `LOCATION_CLOSED` or `LOCATION_UNKNOWN`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ContainerAppCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerApp | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerAppCreate,
    org_id: UUID | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> ContainerApp | Error | None:
    """Create a container app (nothing runs until its first deploy).

     Gated on `hosting.deploy.manage`. Refused with `403 NOT_OPEN` while container hosting is off for the
    account, `409 TOO_MANY` at the per-organisation ceiling, `400 INVALID` for an unsafe setting (a port
    below 1024, a reserved variable name, a bad domain) and `400 UNKNOWN_PLAN`, and `402 NEEDS_PLAN`
    without a free paid `container_hosting` plan of that size (one app per subscription; staff pilot
    organisations excepted). One free app per account: a second app on the $0 `ctr_free` plan is refused
    with `409 free_one` (upgrade the free app, or create the new app on a paid plan). One free app per
    PERSON: when another account with the same mailbox, browser or address took the free app, a free app
    is refused with `409 free_person` (import, starter launch and trial claim refuse alike). When
    switched on, the first build of a free app whose code owner already has a free app on another
    account of the same person is refused with `409 free_code_owner`. A free app is also refused with
    `409 free_ip_limit` once accounts that signed up from the same IP hold 3 live free apps (30 days; a
    paid plan is never limited). The app gets a unique `slug` and the address `host`. The same request
    sent again by the same person within 60 seconds (its answer was lost) answers `201` with the app it
    already made and creates nothing; with the same `Idempotency-Key` that holds for 24 hours.
    `location` picks where it runs, on every plan. A location that cannot take the plan is refused with
    `400 LOCATION_FULL`, `LOCATION_TOO_BIG`, `LOCATION_CLOSED` or `LOCATION_UNKNOWN`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ContainerAppCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerApp | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
            idempotency_key=idempotency_key,
        )
    ).parsed
