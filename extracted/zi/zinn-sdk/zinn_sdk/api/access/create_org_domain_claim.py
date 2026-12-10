from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.org_domain_claim import OrgDomainClaim
from ...models.org_domain_claim_input import OrgDomainClaimInput
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: OrgDomainClaimInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/domains".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | OrgDomainClaim | None:
    if response.status_code == 201:
        response_201 = OrgDomainClaim.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | OrgDomainClaim]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgDomainClaimInput,
) -> Response[Error | OrgDomainClaim]:
    """Claim an e-mail domain for an org.

     Starts a claim and returns the TXT record to publish at `_domain-verify.<domain>`. The domain is
    lower-cased and IDNA-encoded; a URL, an e-mail address, a wildcard or a bare top-level name is
    refused (422). 409 when the domain is already on the org's list (`DUPLICATE`) or the org holds the
    maximum number of claims (`LIMIT`). Requires `org.update`; audit-logged (`org.domain.claimed`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgDomainClaimInput): A domain an org says it owns (DAY-1022).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgDomainClaim]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgDomainClaimInput,
) -> Error | OrgDomainClaim | None:
    """Claim an e-mail domain for an org.

     Starts a claim and returns the TXT record to publish at `_domain-verify.<domain>`. The domain is
    lower-cased and IDNA-encoded; a URL, an e-mail address, a wildcard or a bare top-level name is
    refused (422). 409 when the domain is already on the org's list (`DUPLICATE`) or the org holds the
    maximum number of claims (`LIMIT`). Requires `org.update`; audit-logged (`org.domain.claimed`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgDomainClaimInput): A domain an org says it owns (DAY-1022).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgDomainClaim
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgDomainClaimInput,
) -> Response[Error | OrgDomainClaim]:
    """Claim an e-mail domain for an org.

     Starts a claim and returns the TXT record to publish at `_domain-verify.<domain>`. The domain is
    lower-cased and IDNA-encoded; a URL, an e-mail address, a wildcard or a bare top-level name is
    refused (422). 409 when the domain is already on the org's list (`DUPLICATE`) or the org holds the
    maximum number of claims (`LIMIT`). Requires `org.update`; audit-logged (`org.domain.claimed`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgDomainClaimInput): A domain an org says it owns (DAY-1022).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgDomainClaim]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgDomainClaimInput,
) -> Error | OrgDomainClaim | None:
    """Claim an e-mail domain for an org.

     Starts a claim and returns the TXT record to publish at `_domain-verify.<domain>`. The domain is
    lower-cased and IDNA-encoded; a URL, an e-mail address, a wildcard or a bare top-level name is
    refused (422). 409 when the domain is already on the org's list (`DUPLICATE`) or the org holds the
    maximum number of claims (`LIMIT`). Requires `org.update`; audit-logged (`org.domain.claimed`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgDomainClaimInput): A domain an org says it owns (DAY-1022).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgDomainClaim
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
