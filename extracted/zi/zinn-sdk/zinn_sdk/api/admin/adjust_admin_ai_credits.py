from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_credit_adjust import AdminAiCreditAdjust
from ...models.admin_ai_credits import AdminAiCredits
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdminAiCreditAdjust,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai/credits/{org_id}/adjust".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminAiCredits | Error | None:
    if response.status_code == 201:
        response_201 = AdminAiCredits.from_dict(response.json())

        return response_201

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
) -> Response[AdminAiCredits | Error]:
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
    body: AdminAiCreditAdjust,
) -> Response[AdminAiCredits | Error]:
    """Move an organization's AI credit balance by hand (staff).

     Appends one signed entry to the credit ledger and writes an audit row naming the staff actor, the
    amount and the reason.

    `delta_micros` is **signed** deliberately: an agent who over-credited somebody by a factor of ten
    must be able to put it back, and forcing that through a refund they never took is how a ledger
    acquires rows that mean the wrong thing. The ledger is append-only either way — this writes a new
    entry and never edits one.

    Requires `billing.payment.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminAiCreditAdjust):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiCredits | Error]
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
    body: AdminAiCreditAdjust,
) -> AdminAiCredits | Error | None:
    """Move an organization's AI credit balance by hand (staff).

     Appends one signed entry to the credit ledger and writes an audit row naming the staff actor, the
    amount and the reason.

    `delta_micros` is **signed** deliberately: an agent who over-credited somebody by a factor of ten
    must be able to put it back, and forcing that through a refund they never took is how a ledger
    acquires rows that mean the wrong thing. The ledger is append-only either way — this writes a new
    entry and never edits one.

    Requires `billing.payment.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminAiCreditAdjust):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiCredits | Error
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
    body: AdminAiCreditAdjust,
) -> Response[AdminAiCredits | Error]:
    """Move an organization's AI credit balance by hand (staff).

     Appends one signed entry to the credit ledger and writes an audit row naming the staff actor, the
    amount and the reason.

    `delta_micros` is **signed** deliberately: an agent who over-credited somebody by a factor of ten
    must be able to put it back, and forcing that through a refund they never took is how a ledger
    acquires rows that mean the wrong thing. The ledger is append-only either way — this writes a new
    entry and never edits one.

    Requires `billing.payment.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminAiCreditAdjust):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiCredits | Error]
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
    body: AdminAiCreditAdjust,
) -> AdminAiCredits | Error | None:
    """Move an organization's AI credit balance by hand (staff).

     Appends one signed entry to the credit ledger and writes an audit row naming the staff actor, the
    amount and the reason.

    `delta_micros` is **signed** deliberately: an agent who over-credited somebody by a factor of ten
    must be able to put it back, and forcing that through a refund they never took is how a ledger
    acquires rows that mean the wrong thing. The ledger is append-only either way — this writes a new
    entry and never edits one.

    Requires `billing.payment.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminAiCreditAdjust):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiCredits | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
