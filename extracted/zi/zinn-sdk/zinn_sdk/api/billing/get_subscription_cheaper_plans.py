from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.subscription_cheaper_plans import SubscriptionCheaperPlans
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/subscriptions/{subscription_id}/plan/cheaper".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubscriptionCheaperPlans | None:
    if response.status_code == 200:
        response_200 = SubscriptionCheaperPlans.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SubscriptionCheaperPlans]:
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
) -> Response[Error | SubscriptionCheaperPlans]:
    """List the cheaper plans offered in place of cancelling.

     The cancel flow's one alternative (owner answer A222): before renewal is switched off, the customer
    is offered a cheaper plan in the SAME product line, never a discount and never a pause. Drawn from
    `getSubscriptionPlanChoices`, keeping only options that are `eligible`, in the same currency and
    billing interval, priced below the current plan and on the subscription's own product line; closest
    in price first.

    Every money figure is an integer in minor units computed by the engine: `saving_minor` is the per-
    period difference from the current plan, and `total_minor` is what the change would charge now, to
    be sent back as `expected_total_minor` to `changeSubscriptionPlan`. An empty `offers` means the
    cancel flow goes straight to its confirmation. `404` for another tenant's subscription as for a
    missing one. Requires `billing.view`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionCheaperPlans]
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
) -> Error | SubscriptionCheaperPlans | None:
    """List the cheaper plans offered in place of cancelling.

     The cancel flow's one alternative (owner answer A222): before renewal is switched off, the customer
    is offered a cheaper plan in the SAME product line, never a discount and never a pause. Drawn from
    `getSubscriptionPlanChoices`, keeping only options that are `eligible`, in the same currency and
    billing interval, priced below the current plan and on the subscription's own product line; closest
    in price first.

    Every money figure is an integer in minor units computed by the engine: `saving_minor` is the per-
    period difference from the current plan, and `total_minor` is what the change would charge now, to
    be sent back as `expected_total_minor` to `changeSubscriptionPlan`. An empty `offers` means the
    cancel flow goes straight to its confirmation. `404` for another tenant's subscription as for a
    missing one. Requires `billing.view`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionCheaperPlans
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SubscriptionCheaperPlans]:
    """List the cheaper plans offered in place of cancelling.

     The cancel flow's one alternative (owner answer A222): before renewal is switched off, the customer
    is offered a cheaper plan in the SAME product line, never a discount and never a pause. Drawn from
    `getSubscriptionPlanChoices`, keeping only options that are `eligible`, in the same currency and
    billing interval, priced below the current plan and on the subscription's own product line; closest
    in price first.

    Every money figure is an integer in minor units computed by the engine: `saving_minor` is the per-
    period difference from the current plan, and `total_minor` is what the change would charge now, to
    be sent back as `expected_total_minor` to `changeSubscriptionPlan`. An empty `offers` means the
    cancel flow goes straight to its confirmation. `404` for another tenant's subscription as for a
    missing one. Requires `billing.view`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionCheaperPlans]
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
) -> Error | SubscriptionCheaperPlans | None:
    """List the cheaper plans offered in place of cancelling.

     The cancel flow's one alternative (owner answer A222): before renewal is switched off, the customer
    is offered a cheaper plan in the SAME product line, never a discount and never a pause. Drawn from
    `getSubscriptionPlanChoices`, keeping only options that are `eligible`, in the same currency and
    billing interval, priced below the current plan and on the subscription's own product line; closest
    in price first.

    Every money figure is an integer in minor units computed by the engine: `saving_minor` is the per-
    period difference from the current plan, and `total_minor` is what the change would charge now, to
    be sent back as `expected_total_minor` to `changeSubscriptionPlan`. An empty `offers` means the
    cancel flow goes straight to its confirmation. `404` for another tenant's subscription as for a
    missing one. Requires `billing.view`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionCheaperPlans
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
