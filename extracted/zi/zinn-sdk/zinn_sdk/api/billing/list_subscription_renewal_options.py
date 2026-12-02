from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.subscription_renewal_options_page import SubscriptionRenewalOptionsPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/subscriptions/renewal-options",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubscriptionRenewalOptionsPage | None:
    if response.status_code == 200:
        response_200 = SubscriptionRenewalOptionsPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | SubscriptionRenewalOptionsPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | SubscriptionRenewalOptionsPage]:
    """Every renewal card's crypto auto-renew state and one-period prepay quote, in one read.

     For a page of the subscriptions the caller can manage billing for, what `GET
    /v1/subscriptions/{subscriptionId}/crypto-auto-renew` and `GET
    /v1/subscriptions/{subscriptionId}/prepay-quote?periods=1` would each answer — so the billing page
    makes one request instead of two per subscription. The crypto part is read once for the whole page.
    A subscription that cannot be prepaid carries `prepay_quote: null` with the refusal `code` and
    sentence the single quote's `422` would have carried. **Takes no money and creates no row.**

    Cursor-paginated, RLS-scoped; requires `billing.payment.manage` (the key both single endpoints
    require: a quote names a price we will honour).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionRenewalOptionsPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | SubscriptionRenewalOptionsPage | None:
    """Every renewal card's crypto auto-renew state and one-period prepay quote, in one read.

     For a page of the subscriptions the caller can manage billing for, what `GET
    /v1/subscriptions/{subscriptionId}/crypto-auto-renew` and `GET
    /v1/subscriptions/{subscriptionId}/prepay-quote?periods=1` would each answer — so the billing page
    makes one request instead of two per subscription. The crypto part is read once for the whole page.
    A subscription that cannot be prepaid carries `prepay_quote: null` with the refusal `code` and
    sentence the single quote's `422` would have carried. **Takes no money and creates no row.**

    Cursor-paginated, RLS-scoped; requires `billing.payment.manage` (the key both single endpoints
    require: a quote names a price we will honour).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionRenewalOptionsPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | SubscriptionRenewalOptionsPage]:
    """Every renewal card's crypto auto-renew state and one-period prepay quote, in one read.

     For a page of the subscriptions the caller can manage billing for, what `GET
    /v1/subscriptions/{subscriptionId}/crypto-auto-renew` and `GET
    /v1/subscriptions/{subscriptionId}/prepay-quote?periods=1` would each answer — so the billing page
    makes one request instead of two per subscription. The crypto part is read once for the whole page.
    A subscription that cannot be prepaid carries `prepay_quote: null` with the refusal `code` and
    sentence the single quote's `422` would have carried. **Takes no money and creates no row.**

    Cursor-paginated, RLS-scoped; requires `billing.payment.manage` (the key both single endpoints
    require: a quote names a price we will honour).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscriptionRenewalOptionsPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | SubscriptionRenewalOptionsPage | None:
    """Every renewal card's crypto auto-renew state and one-period prepay quote, in one read.

     For a page of the subscriptions the caller can manage billing for, what `GET
    /v1/subscriptions/{subscriptionId}/crypto-auto-renew` and `GET
    /v1/subscriptions/{subscriptionId}/prepay-quote?periods=1` would each answer — so the billing page
    makes one request instead of two per subscription. The crypto part is read once for the whole page.
    A subscription that cannot be prepaid carries `prepay_quote: null` with the refusal `code` and
    sentence the single quote's `422` would have carried. **Takes no money and creates no row.**

    Cursor-paginated, RLS-scoped; requires `billing.payment.manage` (the key both single endpoints
    require: a quote names a price we will honour).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscriptionRenewalOptionsPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
