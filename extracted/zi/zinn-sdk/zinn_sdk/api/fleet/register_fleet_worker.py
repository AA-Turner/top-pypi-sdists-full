from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.worker_identity import WorkerIdentity
from ...models.worker_register_request import WorkerRegisterRequest
from ...types import Response


def _get_kwargs(
    *,
    body: WorkerRegisterRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/fleet/register",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WorkerIdentity | None:
    if response.status_code == 200:
        response_200 = WorkerIdentity.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | WorkerIdentity]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: WorkerRegisterRequest,
) -> Response[Error | WorkerIdentity]:
    """Attach a booting agent to its declared fleet host.

     Called once when a worker-host agent starts. **Idempotent**, and structurally incapable of creating
    a fleet row: the host is the credential's foreign-key target, so re-registering converges the same
    row, and a re-register after the host was deleted cannot resurrect it (the delete cascaded the
    credential away, so the request no longer authenticates).
    **Registration does not make the box placeable.** It writes no status, no `acceptsDeploys` and no
    heartbeat stamp — a box that registers and then dies is still `provisioning` with a null heartbeat,
    and its declared capacity still counts zero toward placeable capacity. Promotion happens on the
    first *heartbeat*.
    The request carries only what a box can honestly observe about itself. There is deliberately no
    capacity/region/pool/driver/`acceptsDeploys` field: those are operator facts set with `manage.py
    register_worker_host`, and a box that could declare `capacity=100000, pool=pbn` would pull every new
    PBN site onto itself.

    Args:
        body (WorkerRegisterRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkerIdentity]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: WorkerRegisterRequest,
) -> Error | WorkerIdentity | None:
    """Attach a booting agent to its declared fleet host.

     Called once when a worker-host agent starts. **Idempotent**, and structurally incapable of creating
    a fleet row: the host is the credential's foreign-key target, so re-registering converges the same
    row, and a re-register after the host was deleted cannot resurrect it (the delete cascaded the
    credential away, so the request no longer authenticates).
    **Registration does not make the box placeable.** It writes no status, no `acceptsDeploys` and no
    heartbeat stamp — a box that registers and then dies is still `provisioning` with a null heartbeat,
    and its declared capacity still counts zero toward placeable capacity. Promotion happens on the
    first *heartbeat*.
    The request carries only what a box can honestly observe about itself. There is deliberately no
    capacity/region/pool/driver/`acceptsDeploys` field: those are operator facts set with `manage.py
    register_worker_host`, and a box that could declare `capacity=100000, pool=pbn` would pull every new
    PBN site onto itself.

    Args:
        body (WorkerRegisterRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkerIdentity
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: WorkerRegisterRequest,
) -> Response[Error | WorkerIdentity]:
    """Attach a booting agent to its declared fleet host.

     Called once when a worker-host agent starts. **Idempotent**, and structurally incapable of creating
    a fleet row: the host is the credential's foreign-key target, so re-registering converges the same
    row, and a re-register after the host was deleted cannot resurrect it (the delete cascaded the
    credential away, so the request no longer authenticates).
    **Registration does not make the box placeable.** It writes no status, no `acceptsDeploys` and no
    heartbeat stamp — a box that registers and then dies is still `provisioning` with a null heartbeat,
    and its declared capacity still counts zero toward placeable capacity. Promotion happens on the
    first *heartbeat*.
    The request carries only what a box can honestly observe about itself. There is deliberately no
    capacity/region/pool/driver/`acceptsDeploys` field: those are operator facts set with `manage.py
    register_worker_host`, and a box that could declare `capacity=100000, pool=pbn` would pull every new
    PBN site onto itself.

    Args:
        body (WorkerRegisterRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkerIdentity]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: WorkerRegisterRequest,
) -> Error | WorkerIdentity | None:
    """Attach a booting agent to its declared fleet host.

     Called once when a worker-host agent starts. **Idempotent**, and structurally incapable of creating
    a fleet row: the host is the credential's foreign-key target, so re-registering converges the same
    row, and a re-register after the host was deleted cannot resurrect it (the delete cascaded the
    credential away, so the request no longer authenticates).
    **Registration does not make the box placeable.** It writes no status, no `acceptsDeploys` and no
    heartbeat stamp — a box that registers and then dies is still `provisioning` with a null heartbeat,
    and its declared capacity still counts zero toward placeable capacity. Promotion happens on the
    first *heartbeat*.
    The request carries only what a box can honestly observe about itself. There is deliberately no
    capacity/region/pool/driver/`acceptsDeploys` field: those are operator facts set with `manage.py
    register_worker_host`, and a box that could declare `capacity=100000, pool=pbn` would pull every new
    PBN site onto itself.

    Args:
        body (WorkerRegisterRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkerIdentity
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
