from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cancellation_survey_preview import CancellationSurveyPreview
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/subscriptions/{subscription_id}/cancel".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CancellationSurveyPreview | Error | None:
    if response.status_code == 200:
        response_200 = CancellationSurveyPreview.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CancellationSurveyPreview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CancellationSurveyPreview | Error]:
    """The exit survey for this plan, and whether the free-month stay offer applies.

     A read that changes nothing (owner order 2026-12-05, DAY-0928): the reasons a customer picks from
    before a cancel or close, the plan's monthly value, and whether the one free month offered instead
    of leaving applies (`free_month.eligible`; never on a $0 or complimentary plan, nor while periods
    are owed). Requires `billing.payment.manage`; another tenant's plan is `404`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CancellationSurveyPreview | Error]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CancellationSurveyPreview | Error | None:
    """The exit survey for this plan, and whether the free-month stay offer applies.

     A read that changes nothing (owner order 2026-12-05, DAY-0928): the reasons a customer picks from
    before a cancel or close, the plan's monthly value, and whether the one free month offered instead
    of leaving applies (`free_month.eligible`; never on a $0 or complimentary plan, nor while periods
    are owed). Requires `billing.payment.manage`; another tenant's plan is `404`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CancellationSurveyPreview | Error
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CancellationSurveyPreview | Error]:
    """The exit survey for this plan, and whether the free-month stay offer applies.

     A read that changes nothing (owner order 2026-12-05, DAY-0928): the reasons a customer picks from
    before a cancel or close, the plan's monthly value, and whether the one free month offered instead
    of leaving applies (`free_month.eligible`; never on a $0 or complimentary plan, nor while periods
    are owed). Requires `billing.payment.manage`; another tenant's plan is `404`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CancellationSurveyPreview | Error]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CancellationSurveyPreview | Error | None:
    """The exit survey for this plan, and whether the free-month stay offer applies.

     A read that changes nothing (owner order 2026-12-05, DAY-0928): the reasons a customer picks from
    before a cancel or close, the plan's monthly value, and whether the one free month offered instead
    of leaving applies (`free_month.eligible`; never on a $0 or complimentary plan, nor while periods
    are owed). Requires `billing.payment.manage`; another tenant's plan is `404`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CancellationSurveyPreview | Error
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
