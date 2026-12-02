from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.worker_drain_agent_request import WorkerDrainAgentRequest
from ...models.worker_identity import WorkerIdentity
from ...types import Response


def _get_kwargs(
    *,
    body: WorkerDrainAgentRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/fleet/drain",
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
    body: WorkerDrainAgentRequest,
) -> Response[Error | WorkerIdentity]:
    """Take this host out of placement on graceful shutdown.

     The only availability change a box may make for itself, and safe in the direction it moves: a host
    can take itself **out** of service and never back **in**. Returning requires either the once-only
    first-heartbeat promotion or a staff undrain (`setWorkerDrain`). Idempotent; a `decommissioned` host
    is left alone.

    Args:
        body (WorkerDrainAgentRequest):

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
    body: WorkerDrainAgentRequest,
) -> Error | WorkerIdentity | None:
    """Take this host out of placement on graceful shutdown.

     The only availability change a box may make for itself, and safe in the direction it moves: a host
    can take itself **out** of service and never back **in**. Returning requires either the once-only
    first-heartbeat promotion or a staff undrain (`setWorkerDrain`). Idempotent; a `decommissioned` host
    is left alone.

    Args:
        body (WorkerDrainAgentRequest):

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
    body: WorkerDrainAgentRequest,
) -> Response[Error | WorkerIdentity]:
    """Take this host out of placement on graceful shutdown.

     The only availability change a box may make for itself, and safe in the direction it moves: a host
    can take itself **out** of service and never back **in**. Returning requires either the once-only
    first-heartbeat promotion or a staff undrain (`setWorkerDrain`). Idempotent; a `decommissioned` host
    is left alone.

    Args:
        body (WorkerDrainAgentRequest):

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
    body: WorkerDrainAgentRequest,
) -> Error | WorkerIdentity | None:
    """Take this host out of placement on graceful shutdown.

     The only availability change a box may make for itself, and safe in the direction it moves: a host
    can take itself **out** of service and never back **in**. Returning requires either the once-only
    first-heartbeat promotion or a staff undrain (`setWorkerDrain`). Idempotent; a `decommissioned` host
    is left alone.

    Args:
        body (WorkerDrainAgentRequest):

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
