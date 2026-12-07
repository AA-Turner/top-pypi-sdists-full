from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.subscription_cancelled import SubscriptionCancelled
from ...models.subscription_close_request import SubscriptionCloseRequest
from ...models.subscription_closed import SubscriptionClosed
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: SubscriptionCloseRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/close".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubscriptionCancelled | SubscriptionClosed | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> SubscriptionCancelled | SubscriptionClosed:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = SubscriptionClosed.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = SubscriptionCancelled.from_dict(data)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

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
) -> Response[Error | SubscriptionCancelled | SubscriptionClosed]:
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
    body: SubscriptionCloseRequest,
) -> Response[Error | SubscriptionCancelled | SubscriptionClosed]:
    """Close a plan now; its sites go offline at once.

     **Close now** (owner answer A032, ANS-032). The plan ends at once (`canceled`), the final period's
    usage is invoiced, and every site on it is suspended, so backups follow the suspended-site keep
    rule. No refund, unless `claim_money_back` is true AND the 30-day money-back guarantee applies
    (A260): then a Zinn® credit refund request is opened in the same transaction, and a refused refund
    rolls the close back. An ineligible claim is refused (`422`, `MONEY_BACK_NOT_ELIGIBLE`) before
    anything changes. Any PayPal agreement and NOWPayments plan is cancelled at the provider FIRST; a
    refused PayPal cancel refuses the close with the plan untouched. `confirm` must be `true`. Requires
    `billing.payment.manage`; another tenant's plan is `404`. Audited as `billing.subscription.closed`.
    **The exit survey is required** (DAY-0928), exactly as on `cancelSubscription`; `accept_free_month:
    true` keeps the plan with one free month and closes nothing (`confirm` is then not needed).

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubscriptionCloseRequest): Close a plan now. `confirm` must be `true` unless
            `accept_free_month` is. The exit survey (`reasons`, at least one) is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionCancelled | SubscriptionClosed]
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
    body: SubscriptionCloseRequest,
) -> Error | SubscriptionCancelled | SubscriptionClosed | None:
    """Close a plan now; its sites go offline at once.

     **Close now** (owner answer A032, ANS-032). The plan ends at once (`canceled`), the final period's
    usage is invoiced, and every site on it is suspended, so backups follow the suspended-site keep
    rule. No refund, unless `claim_money_back` is true AND the 30-day money-back guarantee applies
    (A260): then a Zinn® credit refund request is opened in the same transaction, and a refused refund
    rolls the close back. An ineligible claim is refused (`422`, `MONEY_BACK_NOT_ELIGIBLE`) before
    anything changes. Any PayPal agreement and NOWPayments plan is cancelled at the provider FIRST; a
    refused PayPal cancel refuses the close with the plan untouched. `confirm` must be `true`. Requires
    `billing.payment.manage`; another tenant's plan is `404`. Audited as `billing.subscription.closed`.
    **The exit survey is required** (DAY-0928), exactly as on `cancelSubscription`; `accept_free_month:
    true` keeps the plan with one free month and closes nothing (`confirm` is then not needed).

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubscriptionCloseRequest): Close a plan now. `confirm` must be `true` unless
            `accept_free_month` is. The exit survey (`reasons`, at least one) is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionCancelled | SubscriptionClosed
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
    body: SubscriptionCloseRequest,
) -> Response[Error | SubscriptionCancelled | SubscriptionClosed]:
    """Close a plan now; its sites go offline at once.

     **Close now** (owner answer A032, ANS-032). The plan ends at once (`canceled`), the final period's
    usage is invoiced, and every site on it is suspended, so backups follow the suspended-site keep
    rule. No refund, unless `claim_money_back` is true AND the 30-day money-back guarantee applies
    (A260): then a Zinn® credit refund request is opened in the same transaction, and a refused refund
    rolls the close back. An ineligible claim is refused (`422`, `MONEY_BACK_NOT_ELIGIBLE`) before
    anything changes. Any PayPal agreement and NOWPayments plan is cancelled at the provider FIRST; a
    refused PayPal cancel refuses the close with the plan untouched. `confirm` must be `true`. Requires
    `billing.payment.manage`; another tenant's plan is `404`. Audited as `billing.subscription.closed`.
    **The exit survey is required** (DAY-0928), exactly as on `cancelSubscription`; `accept_free_month:
    true` keeps the plan with one free month and closes nothing (`confirm` is then not needed).

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubscriptionCloseRequest): Close a plan now. `confirm` must be `true` unless
            `accept_free_month` is. The exit survey (`reasons`, at least one) is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionCancelled | SubscriptionClosed]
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
    body: SubscriptionCloseRequest,
) -> Error | SubscriptionCancelled | SubscriptionClosed | None:
    """Close a plan now; its sites go offline at once.

     **Close now** (owner answer A032, ANS-032). The plan ends at once (`canceled`), the final period's
    usage is invoiced, and every site on it is suspended, so backups follow the suspended-site keep
    rule. No refund, unless `claim_money_back` is true AND the 30-day money-back guarantee applies
    (A260): then a Zinn® credit refund request is opened in the same transaction, and a refused refund
    rolls the close back. An ineligible claim is refused (`422`, `MONEY_BACK_NOT_ELIGIBLE`) before
    anything changes. Any PayPal agreement and NOWPayments plan is cancelled at the provider FIRST; a
    refused PayPal cancel refuses the close with the plan untouched. `confirm` must be `true`. Requires
    `billing.payment.manage`; another tenant's plan is `404`. Audited as `billing.subscription.closed`.
    **The exit survey is required** (DAY-0928), exactly as on `cancelSubscription`; `accept_free_month:
    true` keeps the plan with one free month and closes nothing (`confirm` is then not needed).

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubscriptionCloseRequest): Close a plan now. `confirm` must be `true` unless
            `accept_free_month` is. The exit survey (`reasons`, at least one) is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionCancelled | SubscriptionClosed
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
            body=body,
        )
    ).parsed
