from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_proposal import AgentProposal
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    proposal_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/proposals/{proposal_id}/revert".format(
            proposal_id=quote(str(proposal_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgentProposal | Error | None:
    if response.status_code == 200:
        response_200 = AgentProposal.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgentProposal | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentProposal | Error]:
    """Put an applied change back.

     Undoes a proposal that has been applied, restoring the values captured before it ran. Gated exactly
    as approving is — the caller must hold the action's own permission in the proposal's organization —
    because undoing a change is not a lesser act than making it.

    ⛔ An action whose effect clears on its own (a cache purge) is a `422` saying so, not a silent
    success: there is nothing to put back, and reporting one would be a claim that something happened.

    ⭐ This is also what earns a capability its rung 2. `revert_verified_at` is stamped by a revert that
    actually RAN, never by a form — the authority ladder wants an event rather than an intention.

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentProposal | Error]
    """

    kwargs = _get_kwargs(
        proposal_id=proposal_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AgentProposal | Error | None:
    """Put an applied change back.

     Undoes a proposal that has been applied, restoring the values captured before it ran. Gated exactly
    as approving is — the caller must hold the action's own permission in the proposal's organization —
    because undoing a change is not a lesser act than making it.

    ⛔ An action whose effect clears on its own (a cache purge) is a `422` saying so, not a silent
    success: there is nothing to put back, and reporting one would be a claim that something happened.

    ⭐ This is also what earns a capability its rung 2. `revert_verified_at` is stamped by a revert that
    actually RAN, never by a form — the authority ladder wants an event rather than an intention.

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentProposal | Error
    """

    return sync_detailed(
        proposal_id=proposal_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentProposal | Error]:
    """Put an applied change back.

     Undoes a proposal that has been applied, restoring the values captured before it ran. Gated exactly
    as approving is — the caller must hold the action's own permission in the proposal's organization —
    because undoing a change is not a lesser act than making it.

    ⛔ An action whose effect clears on its own (a cache purge) is a `422` saying so, not a silent
    success: there is nothing to put back, and reporting one would be a claim that something happened.

    ⭐ This is also what earns a capability its rung 2. `revert_verified_at` is stamped by a revert that
    actually RAN, never by a form — the authority ladder wants an event rather than an intention.

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentProposal | Error]
    """

    kwargs = _get_kwargs(
        proposal_id=proposal_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AgentProposal | Error | None:
    """Put an applied change back.

     Undoes a proposal that has been applied, restoring the values captured before it ran. Gated exactly
    as approving is — the caller must hold the action's own permission in the proposal's organization —
    because undoing a change is not a lesser act than making it.

    ⛔ An action whose effect clears on its own (a cache purge) is a `422` saying so, not a silent
    success: there is nothing to put back, and reporting one would be a claim that something happened.

    ⭐ This is also what earns a capability its rung 2. `revert_verified_at` is stamped by a revert that
    actually RAN, never by a form — the authority ladder wants an event rather than an intention.

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentProposal | Error
    """

    return (
        await asyncio_detailed(
            proposal_id=proposal_id,
            client=client,
        )
    ).parsed
