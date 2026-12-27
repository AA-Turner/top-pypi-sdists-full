from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_proposal import AgentProposal
from ...models.agent_proposal_decision import AgentProposalDecision
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    proposal_id: UUID,
    *,
    body: AgentProposalDecision,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/proposals/{proposal_id}/decision".format(
            proposal_id=quote(str(proposal_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: AgentProposalDecision,
) -> Response[AgentProposal | Error]:
    """Approve or reject one proposal.

     Approving APPLIES the action, **under the approver's own permissions**. The caller must hold the
    permission the action itself requires, in the proposal's own organization — so approving can never
    reach further than the approver could reach by hand. A caller without it gets a `404`, never a
    `403`: answering "forbidden" would confirm the proposal exists.

    ⛔ Not idempotent and not retryable. A second approval of an already-decided proposal is a `422`,
    which is the correct answer — a retry that applied the change twice would be a second cache purge or
    a second policy write nobody asked for.

    Approving a proposal with `needs_confirmation: true` without `confirmed: true` is also a `422`:
    nothing changes and the proposal stays open.

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgentProposalDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentProposal | Error]
    """

    kwargs = _get_kwargs(
        proposal_id=proposal_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgentProposalDecision,
) -> AgentProposal | Error | None:
    """Approve or reject one proposal.

     Approving APPLIES the action, **under the approver's own permissions**. The caller must hold the
    permission the action itself requires, in the proposal's own organization — so approving can never
    reach further than the approver could reach by hand. A caller without it gets a `404`, never a
    `403`: answering "forbidden" would confirm the proposal exists.

    ⛔ Not idempotent and not retryable. A second approval of an already-decided proposal is a `422`,
    which is the correct answer — a retry that applied the change twice would be a second cache purge or
    a second policy write nobody asked for.

    Approving a proposal with `needs_confirmation: true` without `confirmed: true` is also a `422`:
    nothing changes and the proposal stays open.

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgentProposalDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentProposal | Error
    """

    return sync_detailed(
        proposal_id=proposal_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgentProposalDecision,
) -> Response[AgentProposal | Error]:
    """Approve or reject one proposal.

     Approving APPLIES the action, **under the approver's own permissions**. The caller must hold the
    permission the action itself requires, in the proposal's own organization — so approving can never
    reach further than the approver could reach by hand. A caller without it gets a `404`, never a
    `403`: answering "forbidden" would confirm the proposal exists.

    ⛔ Not idempotent and not retryable. A second approval of an already-decided proposal is a `422`,
    which is the correct answer — a retry that applied the change twice would be a second cache purge or
    a second policy write nobody asked for.

    Approving a proposal with `needs_confirmation: true` without `confirmed: true` is also a `422`:
    nothing changes and the proposal stays open.

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgentProposalDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentProposal | Error]
    """

    kwargs = _get_kwargs(
        proposal_id=proposal_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgentProposalDecision,
) -> AgentProposal | Error | None:
    """Approve or reject one proposal.

     Approving APPLIES the action, **under the approver's own permissions**. The caller must hold the
    permission the action itself requires, in the proposal's own organization — so approving can never
    reach further than the approver could reach by hand. A caller without it gets a `404`, never a
    `403`: answering "forbidden" would confirm the proposal exists.

    ⛔ Not idempotent and not retryable. A second approval of an already-decided proposal is a `422`,
    which is the correct answer — a retry that applied the change twice would be a second cache purge or
    a second policy write nobody asked for.

    Approving a proposal with `needs_confirmation: true` without `confirmed: true` is also a `422`:
    nothing changes and the proposal stays open.

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgentProposalDecision):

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
            body=body,
        )
    ).parsed
