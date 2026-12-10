from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.org_domain_claim_check import OrgDomainClaimCheck
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    claim_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/domains/{claim_id}/verify".format(
            org_id=quote(str(org_id), safe=""),
            claim_id=quote(str(claim_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrgDomainClaimCheck | None:
    if response.status_code == 200:
        response_200 = OrgDomainClaimCheck.from_dict(response.json())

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
) -> Response[Error | OrgDomainClaimCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    claim_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OrgDomainClaimCheck]:
    """Check a domain claim's TXT record now.

     Looks the TXT record up once on a public resolver. `result` is `verified`, `not_found` (the resolver
    answered and the record is not there yet), `unanswered` (the resolver did not answer; try again) or
    `held` (another org has already verified this domain). The hourly sweep runs the same check on every
    pending claim. Requires `org.update`; audit-logged on success (`org.domain.verified`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        claim_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgDomainClaimCheck]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        claim_id=claim_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    claim_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OrgDomainClaimCheck | None:
    """Check a domain claim's TXT record now.

     Looks the TXT record up once on a public resolver. `result` is `verified`, `not_found` (the resolver
    answered and the record is not there yet), `unanswered` (the resolver did not answer; try again) or
    `held` (another org has already verified this domain). The hourly sweep runs the same check on every
    pending claim. Requires `org.update`; audit-logged on success (`org.domain.verified`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        claim_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgDomainClaimCheck
    """

    return sync_detailed(
        org_id=org_id,
        claim_id=claim_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    claim_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OrgDomainClaimCheck]:
    """Check a domain claim's TXT record now.

     Looks the TXT record up once on a public resolver. `result` is `verified`, `not_found` (the resolver
    answered and the record is not there yet), `unanswered` (the resolver did not answer; try again) or
    `held` (another org has already verified this domain). The hourly sweep runs the same check on every
    pending claim. Requires `org.update`; audit-logged on success (`org.domain.verified`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        claim_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgDomainClaimCheck]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        claim_id=claim_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    claim_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OrgDomainClaimCheck | None:
    """Check a domain claim's TXT record now.

     Looks the TXT record up once on a public resolver. `result` is `verified`, `not_found` (the resolver
    answered and the record is not there yet), `unanswered` (the resolver did not answer; try again) or
    `held` (another org has already verified this domain). The hourly sweep runs the same check on every
    pending claim. Requires `org.update`; audit-logged on success (`org.domain.verified`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        claim_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgDomainClaimCheck
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            claim_id=claim_id,
            client=client,
        )
    ).parsed
