from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.renewal_method import RenewalMethod
from ...models.renewal_method_request import RenewalMethodRequest
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: RenewalMethodRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/subscriptions/{subscription_id}/renewal-method".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | RenewalMethod | None:
    if response.status_code == 200:
        response_200 = RenewalMethod.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[Error | RenewalMethod]:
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
    body: RenewalMethodRequest,
) -> Response[Error | RenewalMethod]:
    """Change how this plan renews, with nothing charged.

     Switch between renewing **automatically** and paying **by hand** (by hand KEEPS the plan: each
    renewal is invoiced ahead with a pay link and no stored card or PayPal agreement is charged; account
    credit still settles it), and choose the method an automatic renewal uses: `card` or `paypal`.

    P6c-026: `crypto` is a preference INSIDE paying by hand, never an automatic charge. `method: crypto`
    is always stored as `by_hand` whatever `mode` is sent (an older client posting `auto` + `crypto`
    gets by hand): each renewal is invoiced ahead and the invoice e-mail carries a crypto payment link
    that opens the order's pay step on crypto. Moving the plan to `auto` with `card` or `paypal` ends
    the crypto preference.

    ⛔⛔ The old provider is cancelled **first** (a PayPal agreement is cancelled at PayPal before the
    plan is unbound; a crypto auto-renew plan is stopped), the paid-until date is kept and **nothing is
    charged** by this call. Choosing `paypal` returns an `approval_url` and grants nothing until
    PayPal's signed activation webhook arrives. `change_account: true` with `method: paypal` cancels the
    current agreement and opens a new one for a different PayPal account in the same call. Changing the
    card itself is the SCA/3-D Secure setup flow on the payment-methods surface.

    A method the account's market row withholds (DAY-0039) is refused `422` BEFORE the old provider is
    cancelled, so the plan keeps renewing as it did: `PAYPAL_NOT_OFFERED` (refusal
    `refusal.billing.paypalNotOffered`) or the crypto auto-renew codes. PayPal is then not offered by
    `GET` (`paypal_offered: false`) nor by `renewal-options`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenewalMethodRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenewalMethod]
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
    body: RenewalMethodRequest,
) -> Error | RenewalMethod | None:
    """Change how this plan renews, with nothing charged.

     Switch between renewing **automatically** and paying **by hand** (by hand KEEPS the plan: each
    renewal is invoiced ahead with a pay link and no stored card or PayPal agreement is charged; account
    credit still settles it), and choose the method an automatic renewal uses: `card` or `paypal`.

    P6c-026: `crypto` is a preference INSIDE paying by hand, never an automatic charge. `method: crypto`
    is always stored as `by_hand` whatever `mode` is sent (an older client posting `auto` + `crypto`
    gets by hand): each renewal is invoiced ahead and the invoice e-mail carries a crypto payment link
    that opens the order's pay step on crypto. Moving the plan to `auto` with `card` or `paypal` ends
    the crypto preference.

    ⛔⛔ The old provider is cancelled **first** (a PayPal agreement is cancelled at PayPal before the
    plan is unbound; a crypto auto-renew plan is stopped), the paid-until date is kept and **nothing is
    charged** by this call. Choosing `paypal` returns an `approval_url` and grants nothing until
    PayPal's signed activation webhook arrives. `change_account: true` with `method: paypal` cancels the
    current agreement and opens a new one for a different PayPal account in the same call. Changing the
    card itself is the SCA/3-D Secure setup flow on the payment-methods surface.

    A method the account's market row withholds (DAY-0039) is refused `422` BEFORE the old provider is
    cancelled, so the plan keeps renewing as it did: `PAYPAL_NOT_OFFERED` (refusal
    `refusal.billing.paypalNotOffered`) or the crypto auto-renew codes. PayPal is then not offered by
    `GET` (`paypal_offered: false`) nor by `renewal-options`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenewalMethodRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenewalMethod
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
    body: RenewalMethodRequest,
) -> Response[Error | RenewalMethod]:
    """Change how this plan renews, with nothing charged.

     Switch between renewing **automatically** and paying **by hand** (by hand KEEPS the plan: each
    renewal is invoiced ahead with a pay link and no stored card or PayPal agreement is charged; account
    credit still settles it), and choose the method an automatic renewal uses: `card` or `paypal`.

    P6c-026: `crypto` is a preference INSIDE paying by hand, never an automatic charge. `method: crypto`
    is always stored as `by_hand` whatever `mode` is sent (an older client posting `auto` + `crypto`
    gets by hand): each renewal is invoiced ahead and the invoice e-mail carries a crypto payment link
    that opens the order's pay step on crypto. Moving the plan to `auto` with `card` or `paypal` ends
    the crypto preference.

    ⛔⛔ The old provider is cancelled **first** (a PayPal agreement is cancelled at PayPal before the
    plan is unbound; a crypto auto-renew plan is stopped), the paid-until date is kept and **nothing is
    charged** by this call. Choosing `paypal` returns an `approval_url` and grants nothing until
    PayPal's signed activation webhook arrives. `change_account: true` with `method: paypal` cancels the
    current agreement and opens a new one for a different PayPal account in the same call. Changing the
    card itself is the SCA/3-D Secure setup flow on the payment-methods surface.

    A method the account's market row withholds (DAY-0039) is refused `422` BEFORE the old provider is
    cancelled, so the plan keeps renewing as it did: `PAYPAL_NOT_OFFERED` (refusal
    `refusal.billing.paypalNotOffered`) or the crypto auto-renew codes. PayPal is then not offered by
    `GET` (`paypal_offered: false`) nor by `renewal-options`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenewalMethodRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenewalMethod]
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
    body: RenewalMethodRequest,
) -> Error | RenewalMethod | None:
    """Change how this plan renews, with nothing charged.

     Switch between renewing **automatically** and paying **by hand** (by hand KEEPS the plan: each
    renewal is invoiced ahead with a pay link and no stored card or PayPal agreement is charged; account
    credit still settles it), and choose the method an automatic renewal uses: `card` or `paypal`.

    P6c-026: `crypto` is a preference INSIDE paying by hand, never an automatic charge. `method: crypto`
    is always stored as `by_hand` whatever `mode` is sent (an older client posting `auto` + `crypto`
    gets by hand): each renewal is invoiced ahead and the invoice e-mail carries a crypto payment link
    that opens the order's pay step on crypto. Moving the plan to `auto` with `card` or `paypal` ends
    the crypto preference.

    ⛔⛔ The old provider is cancelled **first** (a PayPal agreement is cancelled at PayPal before the
    plan is unbound; a crypto auto-renew plan is stopped), the paid-until date is kept and **nothing is
    charged** by this call. Choosing `paypal` returns an `approval_url` and grants nothing until
    PayPal's signed activation webhook arrives. `change_account: true` with `method: paypal` cancels the
    current agreement and opens a new one for a different PayPal account in the same call. Changing the
    card itself is the SCA/3-D Secure setup flow on the payment-methods surface.

    A method the account's market row withholds (DAY-0039) is refused `422` BEFORE the old provider is
    cancelled, so the plan keeps renewing as it did: `PAYPAL_NOT_OFFERED` (refusal
    `refusal.billing.paypalNotOffered`) or the crypto auto-renew codes. PayPal is then not offered by
    `GET` (`paypal_offered: false`) nor by `renewal-options`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenewalMethodRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenewalMethod
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
            body=body,
        )
    ).parsed
