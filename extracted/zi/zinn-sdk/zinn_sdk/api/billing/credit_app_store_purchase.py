from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.app_store_credit_result import AppStoreCreditResult
from ...models.credit_app_store_purchase_body import CreditAppStorePurchaseBody
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreditAppStorePurchaseBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/billing/app-store/credit",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AppStoreCreditResult | Error | None:
    if response.status_code == 200:
        response_200 = AppStoreCreditResult.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AppStoreCreditResult.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AppStoreCreditResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreditAppStorePurchaseBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AppStoreCreditResult | Error]:
    """Credit the wallet for a proven App Store purchase, once.

     The iOS app posts the App Store's signed transaction (JWS) after a purchase. The engine proves it
    offline against the pinned Apple Root CA - G3, checks the bundle, this organization's account token,
    the product and the environment, and credits the pack's face value once per App Store
    `transactionId`: a repeat answers `already_credited` and credits nothing. Packs are priced in USD
    and credited in the organization's billing currency at the same house rate a web wallet top-up uses
    (integer minor units); a currency with no stored rate answers 503 `fx_unavailable` and credits
    nothing. The app finishes the store transaction only after this answers. A purchase on a closed or
    stopped account is held for staff: 409 with reason `held`, no credit, and a repeat changes nothing.
    Sandbox (TestFlight) purchases move no money and credit only internal test organizations.
    `app_instance_id` (optional, the Firebase Analytics id) forwards a real purchase to GA4. Credit is
    non-refundable and never expires. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreditAppStorePurchaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AppStoreCreditResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CreditAppStorePurchaseBody,
    org_id: UUID | Unset = UNSET,
) -> AppStoreCreditResult | Error | None:
    """Credit the wallet for a proven App Store purchase, once.

     The iOS app posts the App Store's signed transaction (JWS) after a purchase. The engine proves it
    offline against the pinned Apple Root CA - G3, checks the bundle, this organization's account token,
    the product and the environment, and credits the pack's face value once per App Store
    `transactionId`: a repeat answers `already_credited` and credits nothing. Packs are priced in USD
    and credited in the organization's billing currency at the same house rate a web wallet top-up uses
    (integer minor units); a currency with no stored rate answers 503 `fx_unavailable` and credits
    nothing. The app finishes the store transaction only after this answers. A purchase on a closed or
    stopped account is held for staff: 409 with reason `held`, no credit, and a repeat changes nothing.
    Sandbox (TestFlight) purchases move no money and credit only internal test organizations.
    `app_instance_id` (optional, the Firebase Analytics id) forwards a real purchase to GA4. Credit is
    non-refundable and never expires. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreditAppStorePurchaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AppStoreCreditResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreditAppStorePurchaseBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AppStoreCreditResult | Error]:
    """Credit the wallet for a proven App Store purchase, once.

     The iOS app posts the App Store's signed transaction (JWS) after a purchase. The engine proves it
    offline against the pinned Apple Root CA - G3, checks the bundle, this organization's account token,
    the product and the environment, and credits the pack's face value once per App Store
    `transactionId`: a repeat answers `already_credited` and credits nothing. Packs are priced in USD
    and credited in the organization's billing currency at the same house rate a web wallet top-up uses
    (integer minor units); a currency with no stored rate answers 503 `fx_unavailable` and credits
    nothing. The app finishes the store transaction only after this answers. A purchase on a closed or
    stopped account is held for staff: 409 with reason `held`, no credit, and a repeat changes nothing.
    Sandbox (TestFlight) purchases move no money and credit only internal test organizations.
    `app_instance_id` (optional, the Firebase Analytics id) forwards a real purchase to GA4. Credit is
    non-refundable and never expires. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreditAppStorePurchaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AppStoreCreditResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreditAppStorePurchaseBody,
    org_id: UUID | Unset = UNSET,
) -> AppStoreCreditResult | Error | None:
    """Credit the wallet for a proven App Store purchase, once.

     The iOS app posts the App Store's signed transaction (JWS) after a purchase. The engine proves it
    offline against the pinned Apple Root CA - G3, checks the bundle, this organization's account token,
    the product and the environment, and credits the pack's face value once per App Store
    `transactionId`: a repeat answers `already_credited` and credits nothing. Packs are priced in USD
    and credited in the organization's billing currency at the same house rate a web wallet top-up uses
    (integer minor units); a currency with no stored rate answers 503 `fx_unavailable` and credits
    nothing. The app finishes the store transaction only after this answers. A purchase on a closed or
    stopped account is held for staff: 409 with reason `held`, no credit, and a repeat changes nothing.
    Sandbox (TestFlight) purchases move no money and credit only internal test organizations.
    `app_instance_id` (optional, the Firebase Analytics id) forwards a real purchase to GA4. Credit is
    non-refundable and never expires. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreditAppStorePurchaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AppStoreCreditResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
