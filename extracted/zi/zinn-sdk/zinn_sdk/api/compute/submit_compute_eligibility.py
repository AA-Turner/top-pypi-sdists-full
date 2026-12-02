from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_eligibility import ComputeEligibility
from ...models.compute_eligibility_request import ComputeEligibilityRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ComputeEligibilityRequest,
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
        "url": "/v1/compute/eligibility",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeEligibility | Error | None:
    if response.status_code == 202:
        response_202 = ComputeEligibility.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[ComputeEligibility | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeEligibilityRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeEligibility | Error]:
    """Submit an organisation for verification.

     Moves the organisation to `pending` for a human to review. **202**, because the answer is a decision
    somebody makes rather than something this call performs.

    ⛔ An organisation that is already verified, or already pending, is refused `422` rather than
    silently re-queued: resubmitting would otherwise let a customer suspend their own verification, and
    let a rejected applicant re-enter the queue for ever. Requires `billing.payment.manage` — ⛔ **not**
    `billing.entitlement.manage`, a staff key no customer role holds, which is what this said until
    D10689.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeEligibilityRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeEligibility | Error]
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
    body: ComputeEligibilityRequest,
    org_id: UUID | Unset = UNSET,
) -> ComputeEligibility | Error | None:
    """Submit an organisation for verification.

     Moves the organisation to `pending` for a human to review. **202**, because the answer is a decision
    somebody makes rather than something this call performs.

    ⛔ An organisation that is already verified, or already pending, is refused `422` rather than
    silently re-queued: resubmitting would otherwise let a customer suspend their own verification, and
    let a rejected applicant re-enter the queue for ever. Requires `billing.payment.manage` — ⛔ **not**
    `billing.entitlement.manage`, a staff key no customer role holds, which is what this said until
    D10689.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeEligibilityRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeEligibility | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeEligibilityRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeEligibility | Error]:
    """Submit an organisation for verification.

     Moves the organisation to `pending` for a human to review. **202**, because the answer is a decision
    somebody makes rather than something this call performs.

    ⛔ An organisation that is already verified, or already pending, is refused `422` rather than
    silently re-queued: resubmitting would otherwise let a customer suspend their own verification, and
    let a rejected applicant re-enter the queue for ever. Requires `billing.payment.manage` — ⛔ **not**
    `billing.entitlement.manage`, a staff key no customer role holds, which is what this said until
    D10689.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeEligibilityRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeEligibility | Error]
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
    body: ComputeEligibilityRequest,
    org_id: UUID | Unset = UNSET,
) -> ComputeEligibility | Error | None:
    """Submit an organisation for verification.

     Moves the organisation to `pending` for a human to review. **202**, because the answer is a decision
    somebody makes rather than something this call performs.

    ⛔ An organisation that is already verified, or already pending, is refused `422` rather than
    silently re-queued: resubmitting would otherwise let a customer suspend their own verification, and
    let a rejected applicant re-enter the queue for ever. Requires `billing.payment.manage` — ⛔ **not**
    `billing.entitlement.manage`, a staff key no customer role holds, which is what this said until
    D10689.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeEligibilityRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeEligibility | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
