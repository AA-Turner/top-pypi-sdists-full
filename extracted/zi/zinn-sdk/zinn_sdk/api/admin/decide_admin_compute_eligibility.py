from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_compute_eligibility_decision import AdminComputeEligibilityDecision
from ...models.admin_compute_eligibility_envelope import AdminComputeEligibilityEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdminComputeEligibilityDecision,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/compute/eligibility/{org_id}/decision".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminComputeEligibilityEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminComputeEligibilityEnvelope.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminComputeEligibilityEnvelope | Error]:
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
    body: AdminComputeEligibilityDecision,
) -> Response[AdminComputeEligibilityEnvelope | Error]:
    """Approve or refuse an organisation's own-cloud verification.

     ⛔ `approve` is required rather than defaulted — defaulting it either way makes the decision silently
    for the operator, on the one screen whose entire purpose is that a human made it. A refusal needs a
    reason, which the customer is shown **verbatim**; without one they submit the identical form again.

    The reviewer is recorded from the caller's own identity, never from the body: this is the evidence
    trail for why we let somebody run machines under our account name. Requires the staff key
    `abuse.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminComputeEligibilityDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeEligibilityEnvelope | Error]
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
    body: AdminComputeEligibilityDecision,
) -> AdminComputeEligibilityEnvelope | Error | None:
    """Approve or refuse an organisation's own-cloud verification.

     ⛔ `approve` is required rather than defaulted — defaulting it either way makes the decision silently
    for the operator, on the one screen whose entire purpose is that a human made it. A refusal needs a
    reason, which the customer is shown **verbatim**; without one they submit the identical form again.

    The reviewer is recorded from the caller's own identity, never from the body: this is the evidence
    trail for why we let somebody run machines under our account name. Requires the staff key
    `abuse.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminComputeEligibilityDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeEligibilityEnvelope | Error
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
    body: AdminComputeEligibilityDecision,
) -> Response[AdminComputeEligibilityEnvelope | Error]:
    """Approve or refuse an organisation's own-cloud verification.

     ⛔ `approve` is required rather than defaulted — defaulting it either way makes the decision silently
    for the operator, on the one screen whose entire purpose is that a human made it. A refusal needs a
    reason, which the customer is shown **verbatim**; without one they submit the identical form again.

    The reviewer is recorded from the caller's own identity, never from the body: this is the evidence
    trail for why we let somebody run machines under our account name. Requires the staff key
    `abuse.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminComputeEligibilityDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeEligibilityEnvelope | Error]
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
    body: AdminComputeEligibilityDecision,
) -> AdminComputeEligibilityEnvelope | Error | None:
    """Approve or refuse an organisation's own-cloud verification.

     ⛔ `approve` is required rather than defaulted — defaulting it either way makes the decision silently
    for the operator, on the one screen whose entire purpose is that a human made it. A refusal needs a
    reason, which the customer is shown **verbatim**; without one they submit the identical form again.

    The reviewer is recorded from the caller's own identity, never from the body: this is the evidence
    trail for why we let somebody run machines under our account name. Requires the staff key
    `abuse.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminComputeEligibilityDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeEligibilityEnvelope | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
