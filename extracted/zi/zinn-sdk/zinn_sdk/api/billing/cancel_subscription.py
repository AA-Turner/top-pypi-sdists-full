from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cancellation_survey_answers import CancellationSurveyAnswers
from ...models.error import Error
from ...models.subscription_cancelled import SubscriptionCancelled
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: CancellationSurveyAnswers,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/cancel".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubscriptionCancelled | None:
    if response.status_code == 200:
        response_200 = SubscriptionCancelled.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SubscriptionCancelled]:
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
    body: CancellationSurveyAnswers,
) -> Response[Error | SubscriptionCancelled]:
    """Cancel a plan; it ends when the period already paid for ends.

     **Cancel plan** (owner answer A022, ANS-022). Every day already paid for is kept; at
    `current_period_end` the plan is `expired` and nothing is charged. No refund. Any PayPal agreement
    and NOWPayments plan is cancelled at the provider FIRST; a refused PayPal cancel refuses the request
    with the plan untouched (`422`, or `503` to retry). Undo before the period ends with `POST
    /v1/subscriptions/{subscriptionId}/auto-renew` and `true`. Requires `billing.payment.manage`;
    another tenant's plan is `404`; an ended plan is `422` (`SUBSCRIPTION_ENDED`). Audited as
    `billing.subscription.cancel`. **The exit survey is required** (DAY-0928): at least one `reasons`
    code, refused (`422`) before any payment provider is touched. `accept_free_month: true` takes the
    stay offer instead: nothing is cancelled, the plan's next period is free (`retained: true`, audited
    as `billing.subscription.free_month`); refused with `FREE_MONTH_NOT_AVAILABLE` when the preview says
    it does not apply.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CancellationSurveyAnswers): The exit survey sent with a cancel (DAY-0928).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionCancelled]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CancellationSurveyAnswers,
) -> Error | SubscriptionCancelled | None:
    """Cancel a plan; it ends when the period already paid for ends.

     **Cancel plan** (owner answer A022, ANS-022). Every day already paid for is kept; at
    `current_period_end` the plan is `expired` and nothing is charged. No refund. Any PayPal agreement
    and NOWPayments plan is cancelled at the provider FIRST; a refused PayPal cancel refuses the request
    with the plan untouched (`422`, or `503` to retry). Undo before the period ends with `POST
    /v1/subscriptions/{subscriptionId}/auto-renew` and `true`. Requires `billing.payment.manage`;
    another tenant's plan is `404`; an ended plan is `422` (`SUBSCRIPTION_ENDED`). Audited as
    `billing.subscription.cancel`. **The exit survey is required** (DAY-0928): at least one `reasons`
    code, refused (`422`) before any payment provider is touched. `accept_free_month: true` takes the
    stay offer instead: nothing is cancelled, the plan's next period is free (`retained: true`, audited
    as `billing.subscription.free_month`); refused with `FREE_MONTH_NOT_AVAILABLE` when the preview says
    it does not apply.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CancellationSurveyAnswers): The exit survey sent with a cancel (DAY-0928).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionCancelled
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CancellationSurveyAnswers,
) -> Response[Error | SubscriptionCancelled]:
    """Cancel a plan; it ends when the period already paid for ends.

     **Cancel plan** (owner answer A022, ANS-022). Every day already paid for is kept; at
    `current_period_end` the plan is `expired` and nothing is charged. No refund. Any PayPal agreement
    and NOWPayments plan is cancelled at the provider FIRST; a refused PayPal cancel refuses the request
    with the plan untouched (`422`, or `503` to retry). Undo before the period ends with `POST
    /v1/subscriptions/{subscriptionId}/auto-renew` and `true`. Requires `billing.payment.manage`;
    another tenant's plan is `404`; an ended plan is `422` (`SUBSCRIPTION_ENDED`). Audited as
    `billing.subscription.cancel`. **The exit survey is required** (DAY-0928): at least one `reasons`
    code, refused (`422`) before any payment provider is touched. `accept_free_month: true` takes the
    stay offer instead: nothing is cancelled, the plan's next period is free (`retained: true`, audited
    as `billing.subscription.free_month`); refused with `FREE_MONTH_NOT_AVAILABLE` when the preview says
    it does not apply.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CancellationSurveyAnswers): The exit survey sent with a cancel (DAY-0928).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionCancelled]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CancellationSurveyAnswers,
) -> Error | SubscriptionCancelled | None:
    """Cancel a plan; it ends when the period already paid for ends.

     **Cancel plan** (owner answer A022, ANS-022). Every day already paid for is kept; at
    `current_period_end` the plan is `expired` and nothing is charged. No refund. Any PayPal agreement
    and NOWPayments plan is cancelled at the provider FIRST; a refused PayPal cancel refuses the request
    with the plan untouched (`422`, or `503` to retry). Undo before the period ends with `POST
    /v1/subscriptions/{subscriptionId}/auto-renew` and `true`. Requires `billing.payment.manage`;
    another tenant's plan is `404`; an ended plan is `422` (`SUBSCRIPTION_ENDED`). Audited as
    `billing.subscription.cancel`. **The exit survey is required** (DAY-0928): at least one `reasons`
    code, refused (`422`) before any payment provider is touched. `accept_free_month: true` takes the
    stay offer instead: nothing is cancelled, the plan's next period is free (`retained: true`, audited
    as `billing.subscription.free_month`); refused with `FREE_MONTH_NOT_AVAILABLE` when the preview says
    it does not apply.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CancellationSurveyAnswers): The exit survey sent with a cancel (DAY-0928).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionCancelled
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
            body=body,
        )
    ).parsed
