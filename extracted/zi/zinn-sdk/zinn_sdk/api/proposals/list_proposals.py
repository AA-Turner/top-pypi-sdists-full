from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.proposal_list import ProposalList
from ...models.proposal_status import ProposalStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    status: ProposalStatus | Unset = UNSET,
    source_request_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_source_request_id: str | Unset = UNSET
    if not isinstance(source_request_id, Unset):
        json_source_request_id = str(source_request_id)
    params["source_request_id"] = json_source_request_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/proposals",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ProposalList | None:
    if response.status_code == 200:
        response_200 = ProposalList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ProposalList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: ProposalStatus | Unset = UNSET,
    source_request_id: UUID | Unset = UNSET,
) -> Response[Error | ProposalList]:
    """The proposals this organisation has written — draft, sent, accepted and running.

     A reseller's or agency's priced offers to its own clients (`docs/720`). Requires
    `agency.invoicing.view` — a proposal is the front half of an agency invoice, so whoever reads the
    invoices reads the offers. Newest first, capped at 500.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ProposalStatus | Unset):
        source_request_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProposalList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        source_request_id=source_request_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: ProposalStatus | Unset = UNSET,
    source_request_id: UUID | Unset = UNSET,
) -> Error | ProposalList | None:
    """The proposals this organisation has written — draft, sent, accepted and running.

     A reseller's or agency's priced offers to its own clients (`docs/720`). Requires
    `agency.invoicing.view` — a proposal is the front half of an agency invoice, so whoever reads the
    invoices reads the offers. Newest first, capped at 500.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ProposalStatus | Unset):
        source_request_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProposalList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        status=status,
        source_request_id=source_request_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: ProposalStatus | Unset = UNSET,
    source_request_id: UUID | Unset = UNSET,
) -> Response[Error | ProposalList]:
    """The proposals this organisation has written — draft, sent, accepted and running.

     A reseller's or agency's priced offers to its own clients (`docs/720`). Requires
    `agency.invoicing.view` — a proposal is the front half of an agency invoice, so whoever reads the
    invoices reads the offers. Newest first, capped at 500.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ProposalStatus | Unset):
        source_request_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProposalList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        source_request_id=source_request_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: ProposalStatus | Unset = UNSET,
    source_request_id: UUID | Unset = UNSET,
) -> Error | ProposalList | None:
    """The proposals this organisation has written — draft, sent, accepted and running.

     A reseller's or agency's priced offers to its own clients (`docs/720`). Requires
    `agency.invoicing.view` — a proposal is the front half of an agency invoice, so whoever reads the
    invoices reads the offers. Newest first, capped at 500.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ProposalStatus | Unset):
        source_request_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProposalList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            status=status,
            source_request_id=source_request_id,
        )
    ).parsed
