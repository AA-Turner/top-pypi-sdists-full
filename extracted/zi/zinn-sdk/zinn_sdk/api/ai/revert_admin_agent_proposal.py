from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_agent_proposal import AdminAgentProposal
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    proposal_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai/proposals/{proposal_id}/revert".format(
            proposal_id=quote(str(proposal_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAgentProposal | Error | None:
    if response.status_code == 200:
        response_200 = AdminAgentProposal.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminAgentProposal | Error]:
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
) -> Response[AdminAgentProposal | Error]:
    """Put an applied change back, as staff.

     The staff half of the revert. Reading the queue needs `platform.observability.read`; putting a
    change back needs the **action's own** permission, exactly as approving it does — staff reach is not
    a licence to reach into a customer's site.

    ⭐ This is the endpoint an operator uses to earn a capability its rung 2. For any reversible action
    the ladder requires `revert_verified_at`, and that is stamped only by a revert that actually ran:
    *"a checkbox an operator can tick records an intention, and what rung 2 needs is an event."*

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAgentProposal | Error]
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
) -> AdminAgentProposal | Error | None:
    """Put an applied change back, as staff.

     The staff half of the revert. Reading the queue needs `platform.observability.read`; putting a
    change back needs the **action's own** permission, exactly as approving it does — staff reach is not
    a licence to reach into a customer's site.

    ⭐ This is the endpoint an operator uses to earn a capability its rung 2. For any reversible action
    the ladder requires `revert_verified_at`, and that is stamped only by a revert that actually ran:
    *"a checkbox an operator can tick records an intention, and what rung 2 needs is an event."*

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAgentProposal | Error
    """

    return sync_detailed(
        proposal_id=proposal_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAgentProposal | Error]:
    """Put an applied change back, as staff.

     The staff half of the revert. Reading the queue needs `platform.observability.read`; putting a
    change back needs the **action's own** permission, exactly as approving it does — staff reach is not
    a licence to reach into a customer's site.

    ⭐ This is the endpoint an operator uses to earn a capability its rung 2. For any reversible action
    the ladder requires `revert_verified_at`, and that is stamped only by a revert that actually ran:
    *"a checkbox an operator can tick records an intention, and what rung 2 needs is an event."*

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAgentProposal | Error]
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
) -> AdminAgentProposal | Error | None:
    """Put an applied change back, as staff.

     The staff half of the revert. Reading the queue needs `platform.observability.read`; putting a
    change back needs the **action's own** permission, exactly as approving it does — staff reach is not
    a licence to reach into a customer's site.

    ⭐ This is the endpoint an operator uses to earn a capability its rung 2. For any reversible action
    the ladder requires `revert_verified_at`, and that is stamped only by a revert that actually ran:
    *"a checkbox an operator can tick records an intention, and what rung 2 needs is an event."*

    Args:
        proposal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAgentProposal | Error
    """

    return (
        await asyncio_detailed(
            proposal_id=proposal_id,
            client=client,
        )
    ).parsed
