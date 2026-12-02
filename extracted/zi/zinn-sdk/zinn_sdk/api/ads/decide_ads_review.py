from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_review_decision import AdsReviewDecision
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    review_id: UUID,
    *,
    body: AdsReviewDecision,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/reviews/{review_id}/decide".format(
            connection_id=quote(str(connection_id), safe=""),
            review_id=quote(str(review_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    review_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsReviewDecision,
) -> Response[Error]:
    """The one-click decision on a due review (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_decide`. `keep` records it; `extend` moves the due
    day 7 days on and schedules it again; `pause` pauses its campaigns (for a funnel review, the
    campaigns that spent with no result), each through the approve-first queue as a person's approved
    change with its 30-day Undo; `revert` starts the reviewed change's Undo. A dated campaign's `ending`
    review (MS-WP60, made only by the engine, never through this API) offers `extend30` / `extend60` /
    `extend90`: the campaign's end date moves that many days later on the ad platform, as the clicker's
    approved change with its Undo, and the review is due again 7 days before the new end. Refused when
    the option is not offered (`reviewOptionNotOffered`) or the review is not due (`reviewNotDue`).

    Args:
        connection_id (UUID):
        review_id (UUID):
        body (AdsReviewDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        review_id=review_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    review_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsReviewDecision,
) -> Error | None:
    """The one-click decision on a due review (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_decide`. `keep` records it; `extend` moves the due
    day 7 days on and schedules it again; `pause` pauses its campaigns (for a funnel review, the
    campaigns that spent with no result), each through the approve-first queue as a person's approved
    change with its 30-day Undo; `revert` starts the reviewed change's Undo. A dated campaign's `ending`
    review (MS-WP60, made only by the engine, never through this API) offers `extend30` / `extend60` /
    `extend90`: the campaign's end date moves that many days later on the ad platform, as the clicker's
    approved change with its Undo, and the review is due again 7 days before the new end. Refused when
    the option is not offered (`reviewOptionNotOffered`) or the review is not due (`reviewNotDue`).

    Args:
        connection_id (UUID):
        review_id (UUID):
        body (AdsReviewDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        connection_id=connection_id,
        review_id=review_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    review_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsReviewDecision,
) -> Response[Error]:
    """The one-click decision on a due review (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_decide`. `keep` records it; `extend` moves the due
    day 7 days on and schedules it again; `pause` pauses its campaigns (for a funnel review, the
    campaigns that spent with no result), each through the approve-first queue as a person's approved
    change with its 30-day Undo; `revert` starts the reviewed change's Undo. A dated campaign's `ending`
    review (MS-WP60, made only by the engine, never through this API) offers `extend30` / `extend60` /
    `extend90`: the campaign's end date moves that many days later on the ad platform, as the clicker's
    approved change with its Undo, and the review is due again 7 days before the new end. Refused when
    the option is not offered (`reviewOptionNotOffered`) or the review is not due (`reviewNotDue`).

    Args:
        connection_id (UUID):
        review_id (UUID):
        body (AdsReviewDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        review_id=review_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    review_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsReviewDecision,
) -> Error | None:
    """The one-click decision on a due review (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_decide`. `keep` records it; `extend` moves the due
    day 7 days on and schedules it again; `pause` pauses its campaigns (for a funnel review, the
    campaigns that spent with no result), each through the approve-first queue as a person's approved
    change with its 30-day Undo; `revert` starts the reviewed change's Undo. A dated campaign's `ending`
    review (MS-WP60, made only by the engine, never through this API) offers `extend30` / `extend60` /
    `extend90`: the campaign's end date moves that many days later on the ad platform, as the clicker's
    approved change with its Undo, and the review is due again 7 days before the new end. Refused when
    the option is not offered (`reviewOptionNotOffered`) or the review is not due (`reviewNotDue`).

    Args:
        connection_id (UUID):
        review_id (UUID):
        body (AdsReviewDecision):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            review_id=review_id,
            client=client,
            body=body,
        )
    ).parsed
