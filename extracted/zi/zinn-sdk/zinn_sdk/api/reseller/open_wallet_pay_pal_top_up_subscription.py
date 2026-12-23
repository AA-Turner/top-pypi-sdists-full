from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.open_wallet_pay_pal_top_up_subscription_body import OpenWalletPayPalTopUpSubscriptionBody
from ...models.open_wallet_pay_pal_top_up_subscription_response_200 import OpenWalletPayPalTopUpSubscriptionResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: OpenWalletPayPalTopUpSubscriptionBody,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["currency"] = currency

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wallet/auto-top-up/paypal-subscription",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OpenWalletPayPalTopUpSubscriptionResponse200 | None:
    if response.status_code == 200:
        response_200 = OpenWalletPayPalTopUpSubscriptionResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OpenWalletPayPalTopUpSubscriptionResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OpenWalletPayPalTopUpSubscriptionBody,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | OpenWalletPayPalTopUpSubscriptionResponse200]:
    """Set up an automatic top-up paid by a PayPal Subscription.

     Creates a PayPal Subscription that adds a FIXED amount of credit weekly, monthly or quarterly and
    answers the PayPal approval link. Nothing is charged here: the rule stays disarmed
    (`auto_topup_paypal_status` = `approval_pending`) until PayPal's signed activation webhook arrives,
    and each credit comes only from a signed completed-sale webhook, credited once (a replay is a
    duplicate). Requires `billing.payment.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenWalletPayPalTopUpSubscriptionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenWalletPayPalTopUpSubscriptionResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: OpenWalletPayPalTopUpSubscriptionBody,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | OpenWalletPayPalTopUpSubscriptionResponse200 | None:
    """Set up an automatic top-up paid by a PayPal Subscription.

     Creates a PayPal Subscription that adds a FIXED amount of credit weekly, monthly or quarterly and
    answers the PayPal approval link. Nothing is charged here: the rule stays disarmed
    (`auto_topup_paypal_status` = `approval_pending`) until PayPal's signed activation webhook arrives,
    and each credit comes only from a signed completed-sale webhook, credited once (a replay is a
    duplicate). Requires `billing.payment.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenWalletPayPalTopUpSubscriptionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenWalletPayPalTopUpSubscriptionResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        currency=currency,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OpenWalletPayPalTopUpSubscriptionBody,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | OpenWalletPayPalTopUpSubscriptionResponse200]:
    """Set up an automatic top-up paid by a PayPal Subscription.

     Creates a PayPal Subscription that adds a FIXED amount of credit weekly, monthly or quarterly and
    answers the PayPal approval link. Nothing is charged here: the rule stays disarmed
    (`auto_topup_paypal_status` = `approval_pending`) until PayPal's signed activation webhook arrives,
    and each credit comes only from a signed completed-sale webhook, credited once (a replay is a
    duplicate). Requires `billing.payment.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenWalletPayPalTopUpSubscriptionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenWalletPayPalTopUpSubscriptionResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OpenWalletPayPalTopUpSubscriptionBody,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | OpenWalletPayPalTopUpSubscriptionResponse200 | None:
    """Set up an automatic top-up paid by a PayPal Subscription.

     Creates a PayPal Subscription that adds a FIXED amount of credit weekly, monthly or quarterly and
    answers the PayPal approval link. Nothing is charged here: the rule stays disarmed
    (`auto_topup_paypal_status` = `approval_pending`) until PayPal's signed activation webhook arrives,
    and each credit comes only from a signed completed-sale webhook, credited once (a replay is a
    duplicate). Requires `billing.payment.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenWalletPayPalTopUpSubscriptionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenWalletPayPalTopUpSubscriptionResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            currency=currency,
            org_id=org_id,
        )
    ).parsed
