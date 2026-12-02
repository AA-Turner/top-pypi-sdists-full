from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent import Agent
from ...models.agent_create import AgentCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AgentCreate,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agents",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Agent | Error | None:
    if response.status_code == 201:
        response_201 = Agent.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Agent | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgentCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Agent | Error]:
    """Deploy one agent app on a free Zinn® Agents plan slot.

     Gated on `agents.manage`. Binds the app to one free slot (the named `slot_id`, or the oldest free
    one) and starts the durable provisioning workflow; the agent answers `provisioning` until its pod is
    ready, then `running`. Refused with `402 NO_PLAN` when there is no free slot, `409 PLAN_TOO_SMALL`
    when the plan's memory is below the app's minimum, `409 TOO_MANY` at the per-organisation ceiling,
    `403 NOT_OPEN` while the product is off for the account, and `400 UNKNOWN_APP` (n8n is never offered
    here — its licence allows it only on the customer's own Private Cloud server). The agent is created
    in `org_id` (or the `X-Zinn-Org` the dashboard sends); with neither, only a caller in a single
    organisation can deploy — a caller in several gets `404` rather than a guess.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgentCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Agent | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AgentCreate,
    org_id: UUID | Unset = UNSET,
) -> Agent | Error | None:
    """Deploy one agent app on a free Zinn® Agents plan slot.

     Gated on `agents.manage`. Binds the app to one free slot (the named `slot_id`, or the oldest free
    one) and starts the durable provisioning workflow; the agent answers `provisioning` until its pod is
    ready, then `running`. Refused with `402 NO_PLAN` when there is no free slot, `409 PLAN_TOO_SMALL`
    when the plan's memory is below the app's minimum, `409 TOO_MANY` at the per-organisation ceiling,
    `403 NOT_OPEN` while the product is off for the account, and `400 UNKNOWN_APP` (n8n is never offered
    here — its licence allows it only on the customer's own Private Cloud server). The agent is created
    in `org_id` (or the `X-Zinn-Org` the dashboard sends); with neither, only a caller in a single
    organisation can deploy — a caller in several gets `404` rather than a guess.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgentCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Agent | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgentCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Agent | Error]:
    """Deploy one agent app on a free Zinn® Agents plan slot.

     Gated on `agents.manage`. Binds the app to one free slot (the named `slot_id`, or the oldest free
    one) and starts the durable provisioning workflow; the agent answers `provisioning` until its pod is
    ready, then `running`. Refused with `402 NO_PLAN` when there is no free slot, `409 PLAN_TOO_SMALL`
    when the plan's memory is below the app's minimum, `409 TOO_MANY` at the per-organisation ceiling,
    `403 NOT_OPEN` while the product is off for the account, and `400 UNKNOWN_APP` (n8n is never offered
    here — its licence allows it only on the customer's own Private Cloud server). The agent is created
    in `org_id` (or the `X-Zinn-Org` the dashboard sends); with neither, only a caller in a single
    organisation can deploy — a caller in several gets `404` rather than a guess.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgentCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Agent | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AgentCreate,
    org_id: UUID | Unset = UNSET,
) -> Agent | Error | None:
    """Deploy one agent app on a free Zinn® Agents plan slot.

     Gated on `agents.manage`. Binds the app to one free slot (the named `slot_id`, or the oldest free
    one) and starts the durable provisioning workflow; the agent answers `provisioning` until its pod is
    ready, then `running`. Refused with `402 NO_PLAN` when there is no free slot, `409 PLAN_TOO_SMALL`
    when the plan's memory is below the app's minimum, `409 TOO_MANY` at the per-organisation ceiling,
    `403 NOT_OPEN` while the product is off for the account, and `400 UNKNOWN_APP` (n8n is never offered
    here — its licence allows it only on the customer's own Private Cloud server). The agent is created
    in `org_id` (or the `X-Zinn-Org` the dashboard sends); with neither, only a caller in a single
    organisation can deploy — a caller in several gets `404` rather than a guess.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgentCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Agent | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
