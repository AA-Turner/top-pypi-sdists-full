from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_claim import DomainClaim
from ...models.domain_claim_create import DomainClaimCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    *,
    body: DomainClaimCreate | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/domains/{domain_id}/claim".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DomainClaim | Error | None:
    if response.status_code == 201:
        response_201 = DomainClaim.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DomainClaim | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainClaimCreate | Unset = UNSET,
) -> Response[DomainClaim | Error]:
    """Keep an expiring domain — the platform pays for the next term (staff).

     Records that the platform will pay for this domain's next term, whatever the customer does. Requires
    `platform.domains.register` through a staff org — the key whose own description is *"spends money at
    the registrar"*, which is exactly what a claim commits us to — and is audit-logged in the same
    transaction.

    **A claim changes who pays, and nothing else.** It does not move the domain to another organisation,
    cancel the customer's subscription, or touch their site: they may still be mid-term with a live site
    on it, and re-parenting the row would hide their own domain from them today for a decision that only
    bites at expiry.

    The authority metrics are **captured onto the claim** as they stood when the decision was taken,
    exactly as an order line captures a price. A join would re-render the decision against today's Trust
    Flow, so a domain claimed at TF 42 that has since decayed would read as though someone had claimed a
    worthless one.

    Idempotent: claiming an already-claimed domain returns the existing row untouched rather than re-
    stamping the metrics it was decided on.

    Args:
        domain_id (UUID):
        body (DomainClaimCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainClaim | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainClaimCreate | Unset = UNSET,
) -> DomainClaim | Error | None:
    """Keep an expiring domain — the platform pays for the next term (staff).

     Records that the platform will pay for this domain's next term, whatever the customer does. Requires
    `platform.domains.register` through a staff org — the key whose own description is *"spends money at
    the registrar"*, which is exactly what a claim commits us to — and is audit-logged in the same
    transaction.

    **A claim changes who pays, and nothing else.** It does not move the domain to another organisation,
    cancel the customer's subscription, or touch their site: they may still be mid-term with a live site
    on it, and re-parenting the row would hide their own domain from them today for a decision that only
    bites at expiry.

    The authority metrics are **captured onto the claim** as they stood when the decision was taken,
    exactly as an order line captures a price. A join would re-render the decision against today's Trust
    Flow, so a domain claimed at TF 42 that has since decayed would read as though someone had claimed a
    worthless one.

    Idempotent: claiming an already-claimed domain returns the existing row untouched rather than re-
    stamping the metrics it was decided on.

    Args:
        domain_id (UUID):
        body (DomainClaimCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainClaim | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainClaimCreate | Unset = UNSET,
) -> Response[DomainClaim | Error]:
    """Keep an expiring domain — the platform pays for the next term (staff).

     Records that the platform will pay for this domain's next term, whatever the customer does. Requires
    `platform.domains.register` through a staff org — the key whose own description is *"spends money at
    the registrar"*, which is exactly what a claim commits us to — and is audit-logged in the same
    transaction.

    **A claim changes who pays, and nothing else.** It does not move the domain to another organisation,
    cancel the customer's subscription, or touch their site: they may still be mid-term with a live site
    on it, and re-parenting the row would hide their own domain from them today for a decision that only
    bites at expiry.

    The authority metrics are **captured onto the claim** as they stood when the decision was taken,
    exactly as an order line captures a price. A join would re-render the decision against today's Trust
    Flow, so a domain claimed at TF 42 that has since decayed would read as though someone had claimed a
    worthless one.

    Idempotent: claiming an already-claimed domain returns the existing row untouched rather than re-
    stamping the metrics it was decided on.

    Args:
        domain_id (UUID):
        body (DomainClaimCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainClaim | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainClaimCreate | Unset = UNSET,
) -> DomainClaim | Error | None:
    """Keep an expiring domain — the platform pays for the next term (staff).

     Records that the platform will pay for this domain's next term, whatever the customer does. Requires
    `platform.domains.register` through a staff org — the key whose own description is *"spends money at
    the registrar"*, which is exactly what a claim commits us to — and is audit-logged in the same
    transaction.

    **A claim changes who pays, and nothing else.** It does not move the domain to another organisation,
    cancel the customer's subscription, or touch their site: they may still be mid-term with a live site
    on it, and re-parenting the row would hide their own domain from them today for a decision that only
    bites at expiry.

    The authority metrics are **captured onto the claim** as they stood when the decision was taken,
    exactly as an order line captures a price. A join would re-render the decision against today's Trust
    Flow, so a domain claimed at TF 42 that has since decayed would read as though someone had claimed a
    worthless one.

    Idempotent: claiming an already-claimed domain returns the existing row untouched rather than re-
    stamping the metrics it was decided on.

    Args:
        domain_id (UUID):
        body (DomainClaimCreate | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainClaim | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
