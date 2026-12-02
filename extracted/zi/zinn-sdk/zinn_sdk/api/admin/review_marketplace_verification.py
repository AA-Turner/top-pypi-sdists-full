from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_verification import AdminVerification
from ...models.admin_verification_review import AdminVerificationReview
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    verification_id: UUID,
    *,
    body: AdminVerificationReview,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/verifications/{verification_id}/review".format(
            verification_id=quote(str(verification_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminVerification | Error | None:
    if response.status_code == 200:
        response_200 = AdminVerification.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminVerification | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminVerificationReview,
) -> Response[AdminVerification | Error]:
    """Take a file through review — begin, screen, approve or reject.

     Four moves of one review, sharing a permission, an audit shape and a subject. Every one is audit-
    logged with the actor and what changed (docs/82 §7a: *"who approved, when, which document"*).

    ⛔ `approve` refuses unless everything it rests on is present: every document reviewed, every person
    approved, the sanctions screen recorded and clear, and no open document request. ⛔ `reject` requires
    a reason, which the seller sees verbatim — a rejection with no reason is a seller who uploads the
    same thing again.

    ⛔ Approving is **not** what lets money move on its own: the payout gate re-reads the underlying
    facts, and the database refuses a payout without them regardless of what this endpoint recorded.

    Args:
        verification_id (UUID):
        body (AdminVerificationReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVerification | Error]
    """

    kwargs = _get_kwargs(
        verification_id=verification_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminVerificationReview,
) -> AdminVerification | Error | None:
    """Take a file through review — begin, screen, approve or reject.

     Four moves of one review, sharing a permission, an audit shape and a subject. Every one is audit-
    logged with the actor and what changed (docs/82 §7a: *"who approved, when, which document"*).

    ⛔ `approve` refuses unless everything it rests on is present: every document reviewed, every person
    approved, the sanctions screen recorded and clear, and no open document request. ⛔ `reject` requires
    a reason, which the seller sees verbatim — a rejection with no reason is a seller who uploads the
    same thing again.

    ⛔ Approving is **not** what lets money move on its own: the payout gate re-reads the underlying
    facts, and the database refuses a payout without them regardless of what this endpoint recorded.

    Args:
        verification_id (UUID):
        body (AdminVerificationReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVerification | Error
    """

    return sync_detailed(
        verification_id=verification_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminVerificationReview,
) -> Response[AdminVerification | Error]:
    """Take a file through review — begin, screen, approve or reject.

     Four moves of one review, sharing a permission, an audit shape and a subject. Every one is audit-
    logged with the actor and what changed (docs/82 §7a: *"who approved, when, which document"*).

    ⛔ `approve` refuses unless everything it rests on is present: every document reviewed, every person
    approved, the sanctions screen recorded and clear, and no open document request. ⛔ `reject` requires
    a reason, which the seller sees verbatim — a rejection with no reason is a seller who uploads the
    same thing again.

    ⛔ Approving is **not** what lets money move on its own: the payout gate re-reads the underlying
    facts, and the database refuses a payout without them regardless of what this endpoint recorded.

    Args:
        verification_id (UUID):
        body (AdminVerificationReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVerification | Error]
    """

    kwargs = _get_kwargs(
        verification_id=verification_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminVerificationReview,
) -> AdminVerification | Error | None:
    """Take a file through review — begin, screen, approve or reject.

     Four moves of one review, sharing a permission, an audit shape and a subject. Every one is audit-
    logged with the actor and what changed (docs/82 §7a: *"who approved, when, which document"*).

    ⛔ `approve` refuses unless everything it rests on is present: every document reviewed, every person
    approved, the sanctions screen recorded and clear, and no open document request. ⛔ `reject` requires
    a reason, which the seller sees verbatim — a rejection with no reason is a seller who uploads the
    same thing again.

    ⛔ Approving is **not** what lets money move on its own: the payout gate re-reads the underlying
    facts, and the database refuses a payout without them regardless of what this endpoint recorded.

    Args:
        verification_id (UUID):
        body (AdminVerificationReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVerification | Error
    """

    return (
        await asyncio_detailed(
            verification_id=verification_id,
            client=client,
            body=body,
        )
    ).parsed
