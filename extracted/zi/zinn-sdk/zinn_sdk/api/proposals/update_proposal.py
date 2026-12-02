from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.proposal import Proposal
from ...models.proposal_input import ProposalInput
from ...types import UNSET, Response, Unset


def _get_kwargs(
    proposal_id: UUID,
    *,
    body: ProposalInput,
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
        "method": "patch",
        "url": "/v1/proposals/{proposal_id}".format(
            proposal_id=quote(str(proposal_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Proposal | None:
    if response.status_code == 200:
        response_200 = Proposal.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Proposal]:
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
    body: ProposalInput,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | Proposal]:
    """Edit a proposal before it is accepted.

     ⛔ Refused (`422`) once accepted — the accepted revision is the agreement. Editing a SENT proposal
    does not change what the recipient reads until it is sent again, which issues a new revision and
    replaces their link.

    Args:
        proposal_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProposalInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Proposal]
    """

    kwargs = _get_kwargs(
        proposal_id=proposal_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProposalInput,
    org_id: UUID | Unset = UNSET,
) -> Error | Proposal | None:
    """Edit a proposal before it is accepted.

     ⛔ Refused (`422`) once accepted — the accepted revision is the agreement. Editing a SENT proposal
    does not change what the recipient reads until it is sent again, which issues a new revision and
    replaces their link.

    Args:
        proposal_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProposalInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Proposal
    """

    return sync_detailed(
        proposal_id=proposal_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProposalInput,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | Proposal]:
    """Edit a proposal before it is accepted.

     ⛔ Refused (`422`) once accepted — the accepted revision is the agreement. Editing a SENT proposal
    does not change what the recipient reads until it is sent again, which issues a new revision and
    replaces their link.

    Args:
        proposal_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProposalInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Proposal]
    """

    kwargs = _get_kwargs(
        proposal_id=proposal_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    proposal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProposalInput,
    org_id: UUID | Unset = UNSET,
) -> Error | Proposal | None:
    """Edit a proposal before it is accepted.

     ⛔ Refused (`422`) once accepted — the accepted revision is the agreement. Editing a SENT proposal
    does not change what the recipient reads until it is sent again, which issues a new revision and
    replaces their link.

    Args:
        proposal_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProposalInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Proposal
    """

    return (
        await asyncio_detailed(
            proposal_id=proposal_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
