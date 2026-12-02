from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reject_abuse_appeal_body import RejectAbuseAppealBody
from ...models.reject_abuse_appeal_response_200 import RejectAbuseAppealResponse200
from ...types import Response


def _get_kwargs(
    appeal_id: UUID,
    *,
    body: RejectAbuseAppealBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/abuse/appeals/{appeal_id}/reject".format(
            appeal_id=quote(str(appeal_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RejectAbuseAppealResponse200 | None:
    if response.status_code == 200:
        response_200 = RejectAbuseAppealResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RejectAbuseAppealResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    appeal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RejectAbuseAppealBody,
) -> Response[Error | RejectAbuseAppealResponse200]:
    """Reject a review request; the site stays suspended (staff).

     Requires staff + `abuse.manage`. Audit-logged; the customer is told.

    Args:
        appeal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RejectAbuseAppealBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RejectAbuseAppealResponse200]
    """

    kwargs = _get_kwargs(
        appeal_id=appeal_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    appeal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RejectAbuseAppealBody,
) -> Error | RejectAbuseAppealResponse200 | None:
    """Reject a review request; the site stays suspended (staff).

     Requires staff + `abuse.manage`. Audit-logged; the customer is told.

    Args:
        appeal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RejectAbuseAppealBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RejectAbuseAppealResponse200
    """

    return sync_detailed(
        appeal_id=appeal_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    appeal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RejectAbuseAppealBody,
) -> Response[Error | RejectAbuseAppealResponse200]:
    """Reject a review request; the site stays suspended (staff).

     Requires staff + `abuse.manage`. Audit-logged; the customer is told.

    Args:
        appeal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RejectAbuseAppealBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RejectAbuseAppealResponse200]
    """

    kwargs = _get_kwargs(
        appeal_id=appeal_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    appeal_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RejectAbuseAppealBody,
) -> Error | RejectAbuseAppealResponse200 | None:
    """Reject a review request; the site stays suspended (staff).

     Requires staff + `abuse.manage`. Audit-logged; the customer is told.

    Args:
        appeal_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RejectAbuseAppealBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RejectAbuseAppealResponse200
    """

    return (
        await asyncio_detailed(
            appeal_id=appeal_id,
            client=client,
            body=body,
        )
    ).parsed
