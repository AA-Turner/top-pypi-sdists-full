from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.capture_client_wallet_top_up_pay_pal_body import CaptureClientWalletTopUpPayPalBody
from ...models.client_wallet_top_up import ClientWalletTopUp
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    top_up_id: UUID,
    *,
    body: CaptureClientWalletTopUpPayPalBody,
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
        "url": "/v1/wallet/top-ups/{top_up_id}/paypal/capture".format(
            top_up_id=quote(str(top_up_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientWalletTopUp | Error | None:
    if response.status_code == 200:
        response_200 = ClientWalletTopUp.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ClientWalletTopUp.from_dict(response.json())

        return response_202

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ClientWalletTopUp | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    top_up_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CaptureClientWalletTopUpPayPalBody,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWalletTopUp | Error]:
    """Capture a PayPal credit top-up when the buyer returns from PayPal.

     Call it from the PayPal return page with the `token` PayPal put on the return URL (the PayPal order
    id). The top-up is captured and credited once, however this call and PayPal's own approval webhook
    race: both go through one capture under one `PayPal-Request-Id` and one row lock. 200 with the top-
    up as it now stands (`captured`, `failed`, or `pending` while PayPal is still clearing it); a top-up
    that is already settled or failed is returned as it is and nothing is asked of PayPal, so a reload
    is safe. 202 when the capture is running right now on another request: read `GET /v1/wallet/top-ups`
    again shortly. 404 for a top-up that is not yours, is not a PayPal top-up bought from Zinn®, or does
    not match the PayPal order id while it is still pending. Requires `billing.payment.manage`.

    Args:
        top_up_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CaptureClientWalletTopUpPayPalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWalletTopUp | Error]
    """

    kwargs = _get_kwargs(
        top_up_id=top_up_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    top_up_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CaptureClientWalletTopUpPayPalBody,
    org_id: UUID | Unset = UNSET,
) -> ClientWalletTopUp | Error | None:
    """Capture a PayPal credit top-up when the buyer returns from PayPal.

     Call it from the PayPal return page with the `token` PayPal put on the return URL (the PayPal order
    id). The top-up is captured and credited once, however this call and PayPal's own approval webhook
    race: both go through one capture under one `PayPal-Request-Id` and one row lock. 200 with the top-
    up as it now stands (`captured`, `failed`, or `pending` while PayPal is still clearing it); a top-up
    that is already settled or failed is returned as it is and nothing is asked of PayPal, so a reload
    is safe. 202 when the capture is running right now on another request: read `GET /v1/wallet/top-ups`
    again shortly. 404 for a top-up that is not yours, is not a PayPal top-up bought from Zinn®, or does
    not match the PayPal order id while it is still pending. Requires `billing.payment.manage`.

    Args:
        top_up_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CaptureClientWalletTopUpPayPalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWalletTopUp | Error
    """

    return sync_detailed(
        top_up_id=top_up_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    top_up_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CaptureClientWalletTopUpPayPalBody,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWalletTopUp | Error]:
    """Capture a PayPal credit top-up when the buyer returns from PayPal.

     Call it from the PayPal return page with the `token` PayPal put on the return URL (the PayPal order
    id). The top-up is captured and credited once, however this call and PayPal's own approval webhook
    race: both go through one capture under one `PayPal-Request-Id` and one row lock. 200 with the top-
    up as it now stands (`captured`, `failed`, or `pending` while PayPal is still clearing it); a top-up
    that is already settled or failed is returned as it is and nothing is asked of PayPal, so a reload
    is safe. 202 when the capture is running right now on another request: read `GET /v1/wallet/top-ups`
    again shortly. 404 for a top-up that is not yours, is not a PayPal top-up bought from Zinn®, or does
    not match the PayPal order id while it is still pending. Requires `billing.payment.manage`.

    Args:
        top_up_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CaptureClientWalletTopUpPayPalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWalletTopUp | Error]
    """

    kwargs = _get_kwargs(
        top_up_id=top_up_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    top_up_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CaptureClientWalletTopUpPayPalBody,
    org_id: UUID | Unset = UNSET,
) -> ClientWalletTopUp | Error | None:
    """Capture a PayPal credit top-up when the buyer returns from PayPal.

     Call it from the PayPal return page with the `token` PayPal put on the return URL (the PayPal order
    id). The top-up is captured and credited once, however this call and PayPal's own approval webhook
    race: both go through one capture under one `PayPal-Request-Id` and one row lock. 200 with the top-
    up as it now stands (`captured`, `failed`, or `pending` while PayPal is still clearing it); a top-up
    that is already settled or failed is returned as it is and nothing is asked of PayPal, so a reload
    is safe. 202 when the capture is running right now on another request: read `GET /v1/wallet/top-ups`
    again shortly. 404 for a top-up that is not yours, is not a PayPal top-up bought from Zinn®, or does
    not match the PayPal order id while it is still pending. Requires `billing.payment.manage`.

    Args:
        top_up_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CaptureClientWalletTopUpPayPalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWalletTopUp | Error
    """

    return (
        await asyncio_detailed(
            top_up_id=top_up_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
