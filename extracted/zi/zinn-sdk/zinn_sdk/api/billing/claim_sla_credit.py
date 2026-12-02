from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sla_claim_request import SlaClaimRequest
from ...models.sla_credit import SlaCredit
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SlaClaimRequest,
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
        "url": "/v1/sla/claims",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SlaCredit | None:
    if response.status_code == 201:
        response_201 = SlaCredit.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SlaCredit]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SlaClaimRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SlaCredit]:
    """Claim the service credit for one monitored site's month.

     Issues account credit — not cash — as a share of that site's monthly fee, and records it.
    **Idempotent by construction:** one month and one monitor may be credited exactly once, enforced by
    a unique constraint, so a retry, a race and a double click all lose the same way. `credit_percent`
    is read **only** when the month is `unadjudicable`; a measured month is credited at the tier its own
    figure reaches and a better one cannot be claimed. Gated on `sla.claim`.

    Args:
        org_id (UUID | Unset):
        body (SlaClaimRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SlaCredit]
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
    body: SlaClaimRequest,
    org_id: UUID | Unset = UNSET,
) -> Error | SlaCredit | None:
    """Claim the service credit for one monitored site's month.

     Issues account credit — not cash — as a share of that site's monthly fee, and records it.
    **Idempotent by construction:** one month and one monitor may be credited exactly once, enforced by
    a unique constraint, so a retry, a race and a double click all lose the same way. `credit_percent`
    is read **only** when the month is `unadjudicable`; a measured month is credited at the tier its own
    figure reaches and a better one cannot be claimed. Gated on `sla.claim`.

    Args:
        org_id (UUID | Unset):
        body (SlaClaimRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SlaCredit
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SlaClaimRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SlaCredit]:
    """Claim the service credit for one monitored site's month.

     Issues account credit — not cash — as a share of that site's monthly fee, and records it.
    **Idempotent by construction:** one month and one monitor may be credited exactly once, enforced by
    a unique constraint, so a retry, a race and a double click all lose the same way. `credit_percent`
    is read **only** when the month is `unadjudicable`; a measured month is credited at the tier its own
    figure reaches and a better one cannot be claimed. Gated on `sla.claim`.

    Args:
        org_id (UUID | Unset):
        body (SlaClaimRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SlaCredit]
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
    body: SlaClaimRequest,
    org_id: UUID | Unset = UNSET,
) -> Error | SlaCredit | None:
    """Claim the service credit for one monitored site's month.

     Issues account credit — not cash — as a share of that site's monthly fee, and records it.
    **Idempotent by construction:** one month and one monitor may be credited exactly once, enforced by
    a unique constraint, so a retry, a race and a double click all lose the same way. `credit_percent`
    is read **only** when the month is `unadjudicable`; a measured month is credited at the tier its own
    figure reaches and a better one cannot be claimed. Gated on `sla.claim`.

    Args:
        org_id (UUID | Unset):
        body (SlaClaimRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SlaCredit
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
