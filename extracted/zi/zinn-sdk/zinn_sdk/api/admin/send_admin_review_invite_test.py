from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_review_invite_test import AdminReviewInviteTest
from ...models.admin_review_invite_test_request import AdminReviewInviteTestRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminReviewInviteTestRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/review-invites/test-send",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminReviewInviteTest | Error | None:
    if response.status_code == 201:
        response_201 = AdminReviewInviteTest.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminReviewInviteTest | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminReviewInviteTestRequest,
) -> Response[AdminReviewInviteTest | Error]:
    """Send one "[TEST]" receipt-shaped mail to one of OUR mailboxes, blind-copied to Trustpilot.

     The proof the wiring reaches Trustpilot: Trustpilot then sends its invitation to `to`. Only
    addresses on our own domains are accepted (422 otherwise); works with the switch off, needs the
    address. Never counted in the totals. Audit-logged (`review_invites.test_send`). Requires staff +
    `campaigns.manage`.

    Args:
        body (AdminReviewInviteTestRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminReviewInviteTest | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdminReviewInviteTestRequest,
) -> AdminReviewInviteTest | Error | None:
    """Send one "[TEST]" receipt-shaped mail to one of OUR mailboxes, blind-copied to Trustpilot.

     The proof the wiring reaches Trustpilot: Trustpilot then sends its invitation to `to`. Only
    addresses on our own domains are accepted (422 otherwise); works with the switch off, needs the
    address. Never counted in the totals. Audit-logged (`review_invites.test_send`). Requires staff +
    `campaigns.manage`.

    Args:
        body (AdminReviewInviteTestRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminReviewInviteTest | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminReviewInviteTestRequest,
) -> Response[AdminReviewInviteTest | Error]:
    """Send one "[TEST]" receipt-shaped mail to one of OUR mailboxes, blind-copied to Trustpilot.

     The proof the wiring reaches Trustpilot: Trustpilot then sends its invitation to `to`. Only
    addresses on our own domains are accepted (422 otherwise); works with the switch off, needs the
    address. Never counted in the totals. Audit-logged (`review_invites.test_send`). Requires staff +
    `campaigns.manage`.

    Args:
        body (AdminReviewInviteTestRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminReviewInviteTest | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminReviewInviteTestRequest,
) -> AdminReviewInviteTest | Error | None:
    """Send one "[TEST]" receipt-shaped mail to one of OUR mailboxes, blind-copied to Trustpilot.

     The proof the wiring reaches Trustpilot: Trustpilot then sends its invitation to `to`. Only
    addresses on our own domains are accepted (422 otherwise); works with the switch off, needs the
    address. Never counted in the totals. Audit-logged (`review_invites.test_send`). Requires staff +
    `campaigns.manage`.

    Args:
        body (AdminReviewInviteTestRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminReviewInviteTest | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
