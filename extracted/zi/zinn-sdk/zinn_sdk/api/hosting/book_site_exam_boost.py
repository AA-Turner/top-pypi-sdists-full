from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.book_site_exam_boost_body import BookSiteExamBoostBody
from ...models.error import Error
from ...models.site_exam_boost import SiteExamBoost
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: BookSiteExamBoostBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/exam-boost".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteExamBoost | None:
    if response.status_code == 201:
        response_201 = SiteExamBoost.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteExamBoost]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BookSiteExamBoostBody | Unset = UNSET,
) -> Response[Error | SiteExamBoost]:
    """Book an Exam Boost now or for a scheduled start.

     Books a boost starting at `starts_at` (omitted or past = now; at most 180 days ahead). When the
    site's free boost of the year is available it is used and nothing is charged; otherwise the boost is
    bought as the `moodle_exam_boost` extra (wallet credit first, then the saved method on `gateway`). A
    site that already holds a live boost, an account not in good standing (§2.46), a bad start or a
    declined charge is `422` with a `refusal.examBoost.*` key; a missing payment method is `422
    PAYMENT_METHOD_REQUIRED` with the payment step. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BookSiteExamBoostBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteExamBoost]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BookSiteExamBoostBody | Unset = UNSET,
) -> Error | SiteExamBoost | None:
    """Book an Exam Boost now or for a scheduled start.

     Books a boost starting at `starts_at` (omitted or past = now; at most 180 days ahead). When the
    site's free boost of the year is available it is used and nothing is charged; otherwise the boost is
    bought as the `moodle_exam_boost` extra (wallet credit first, then the saved method on `gateway`). A
    site that already holds a live boost, an account not in good standing (§2.46), a bad start or a
    declined charge is `422` with a `refusal.examBoost.*` key; a missing payment method is `422
    PAYMENT_METHOD_REQUIRED` with the payment step. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BookSiteExamBoostBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteExamBoost
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BookSiteExamBoostBody | Unset = UNSET,
) -> Response[Error | SiteExamBoost]:
    """Book an Exam Boost now or for a scheduled start.

     Books a boost starting at `starts_at` (omitted or past = now; at most 180 days ahead). When the
    site's free boost of the year is available it is used and nothing is charged; otherwise the boost is
    bought as the `moodle_exam_boost` extra (wallet credit first, then the saved method on `gateway`). A
    site that already holds a live boost, an account not in good standing (§2.46), a bad start or a
    declined charge is `422` with a `refusal.examBoost.*` key; a missing payment method is `422
    PAYMENT_METHOD_REQUIRED` with the payment step. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BookSiteExamBoostBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteExamBoost]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BookSiteExamBoostBody | Unset = UNSET,
) -> Error | SiteExamBoost | None:
    """Book an Exam Boost now or for a scheduled start.

     Books a boost starting at `starts_at` (omitted or past = now; at most 180 days ahead). When the
    site's free boost of the year is available it is used and nothing is charged; otherwise the boost is
    bought as the `moodle_exam_boost` extra (wallet credit first, then the saved method on `gateway`). A
    site that already holds a live boost, an account not in good standing (§2.46), a bad start or a
    declined charge is `422` with a `refusal.examBoost.*` key; a missing payment method is `422
    PAYMENT_METHOD_REQUIRED` with the payment step. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BookSiteExamBoostBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteExamBoost
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
