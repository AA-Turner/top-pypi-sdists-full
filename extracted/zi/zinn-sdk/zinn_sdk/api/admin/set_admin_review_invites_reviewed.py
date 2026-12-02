from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_review_invites_reviewed_request import AdminReviewInvitesReviewedRequest
from ...models.admin_review_invites_reviewed_result import AdminReviewInvitesReviewedResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminReviewInvitesReviewedRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/review-invites/reviewed",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminReviewInvitesReviewedResult | Error | None:
    if response.status_code == 200:
        response_200 = AdminReviewInvitesReviewedResult.from_dict(response.json())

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
) -> Response[AdminReviewInvitesReviewedResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminReviewInvitesReviewedRequest,
) -> Response[AdminReviewInvitesReviewedResult | Error]:
    """Tick (or clear) "already reviewed us" for one customer.

     `reviewed: true` stops the review ask for that customer for good (its enrollment closes with exit
    reason `reviewed`; one is created closed when the customer was never asked). `reviewed: false`
    clears the tick: asks that already started resume at the next paid renewal, and a customer never
    asked is treated as new again. Audit-logged (`review_invites.reviewed`) whenever something changed.
    Requires staff + `campaigns.manage`.

    Args:
        body (AdminReviewInvitesReviewedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminReviewInvitesReviewedResult | Error]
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
    body: AdminReviewInvitesReviewedRequest,
) -> AdminReviewInvitesReviewedResult | Error | None:
    """Tick (or clear) "already reviewed us" for one customer.

     `reviewed: true` stops the review ask for that customer for good (its enrollment closes with exit
    reason `reviewed`; one is created closed when the customer was never asked). `reviewed: false`
    clears the tick: asks that already started resume at the next paid renewal, and a customer never
    asked is treated as new again. Audit-logged (`review_invites.reviewed`) whenever something changed.
    Requires staff + `campaigns.manage`.

    Args:
        body (AdminReviewInvitesReviewedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminReviewInvitesReviewedResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminReviewInvitesReviewedRequest,
) -> Response[AdminReviewInvitesReviewedResult | Error]:
    """Tick (or clear) "already reviewed us" for one customer.

     `reviewed: true` stops the review ask for that customer for good (its enrollment closes with exit
    reason `reviewed`; one is created closed when the customer was never asked). `reviewed: false`
    clears the tick: asks that already started resume at the next paid renewal, and a customer never
    asked is treated as new again. Audit-logged (`review_invites.reviewed`) whenever something changed.
    Requires staff + `campaigns.manage`.

    Args:
        body (AdminReviewInvitesReviewedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminReviewInvitesReviewedResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminReviewInvitesReviewedRequest,
) -> AdminReviewInvitesReviewedResult | Error | None:
    """Tick (or clear) "already reviewed us" for one customer.

     `reviewed: true` stops the review ask for that customer for good (its enrollment closes with exit
    reason `reviewed`; one is created closed when the customer was never asked). `reviewed: false`
    clears the tick: asks that already started resume at the next paid renewal, and a customer never
    asked is treated as new again. Audit-logged (`review_invites.reviewed`) whenever something changed.
    Requires staff + `campaigns.manage`.

    Args:
        body (AdminReviewInvitesReviewedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminReviewInvitesReviewedResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
