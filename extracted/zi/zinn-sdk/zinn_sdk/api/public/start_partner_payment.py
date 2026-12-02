from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_payment_step import PartnerPaymentStep
from ...models.start_partner_payment_body import StartPartnerPaymentBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    token: str,
    *,
    body: StartPartnerPaymentBody | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pay/partner/{token}".format(
            token=quote(str(token), safe=""),
        ),
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerPaymentStep | None:
    if response.status_code == 200:
        response_200 = PartnerPaymentStep.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | PartnerPaymentStep]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartPartnerPaymentBody | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | PartnerPaymentStep]:
    """Pay a partner's domain order on our checkout. Unauthenticated.

     With an empty body or `{"rail": …}`: the chosen rail is opened. Card gives a card-setup
    `client_token` (`status: setup_required`, nothing charged); PayPal gives a `paypal_order_id` for the
    wallet overlay (`status: paypal_approval_required`, nothing charged); crypto gives a `redirect_url`
    to the vendor invoice. With `setup_intent_id`, after the card form is confirmed: the card is re-read
    from the gateway, refused unless it belongs to this order's organization, recorded, and charged.
    With `paypal_order_id`, after the buyer approved: PayPal is asked to capture — the browser is never
    believed. When the order is paid, `return_url` is the partner's URL to send the browser to. ⛔
    Nothing here decides an order is paid — the capture and the gateway webhook do, as for every order.
    A refusal the payer can act on is a `409` carrying its sentence. A decline answers `200` with
    `status: payment_failed`, its `reason_code`, the `reason_message` for it in `locale`, and the other
    `methods` the order can be paid on.

    Args:
        token (str):
        locale (str | Unset):
        body (StartPartnerPaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPaymentStep]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartPartnerPaymentBody | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | PartnerPaymentStep | None:
    """Pay a partner's domain order on our checkout. Unauthenticated.

     With an empty body or `{"rail": …}`: the chosen rail is opened. Card gives a card-setup
    `client_token` (`status: setup_required`, nothing charged); PayPal gives a `paypal_order_id` for the
    wallet overlay (`status: paypal_approval_required`, nothing charged); crypto gives a `redirect_url`
    to the vendor invoice. With `setup_intent_id`, after the card form is confirmed: the card is re-read
    from the gateway, refused unless it belongs to this order's organization, recorded, and charged.
    With `paypal_order_id`, after the buyer approved: PayPal is asked to capture — the browser is never
    believed. When the order is paid, `return_url` is the partner's URL to send the browser to. ⛔
    Nothing here decides an order is paid — the capture and the gateway webhook do, as for every order.
    A refusal the payer can act on is a `409` carrying its sentence. A decline answers `200` with
    `status: payment_failed`, its `reason_code`, the `reason_message` for it in `locale`, and the other
    `methods` the order can be paid on.

    Args:
        token (str):
        locale (str | Unset):
        body (StartPartnerPaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPaymentStep
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartPartnerPaymentBody | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | PartnerPaymentStep]:
    """Pay a partner's domain order on our checkout. Unauthenticated.

     With an empty body or `{"rail": …}`: the chosen rail is opened. Card gives a card-setup
    `client_token` (`status: setup_required`, nothing charged); PayPal gives a `paypal_order_id` for the
    wallet overlay (`status: paypal_approval_required`, nothing charged); crypto gives a `redirect_url`
    to the vendor invoice. With `setup_intent_id`, after the card form is confirmed: the card is re-read
    from the gateway, refused unless it belongs to this order's organization, recorded, and charged.
    With `paypal_order_id`, after the buyer approved: PayPal is asked to capture — the browser is never
    believed. When the order is paid, `return_url` is the partner's URL to send the browser to. ⛔
    Nothing here decides an order is paid — the capture and the gateway webhook do, as for every order.
    A refusal the payer can act on is a `409` carrying its sentence. A decline answers `200` with
    `status: payment_failed`, its `reason_code`, the `reason_message` for it in `locale`, and the other
    `methods` the order can be paid on.

    Args:
        token (str):
        locale (str | Unset):
        body (StartPartnerPaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPaymentStep]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartPartnerPaymentBody | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | PartnerPaymentStep | None:
    """Pay a partner's domain order on our checkout. Unauthenticated.

     With an empty body or `{"rail": …}`: the chosen rail is opened. Card gives a card-setup
    `client_token` (`status: setup_required`, nothing charged); PayPal gives a `paypal_order_id` for the
    wallet overlay (`status: paypal_approval_required`, nothing charged); crypto gives a `redirect_url`
    to the vendor invoice. With `setup_intent_id`, after the card form is confirmed: the card is re-read
    from the gateway, refused unless it belongs to this order's organization, recorded, and charged.
    With `paypal_order_id`, after the buyer approved: PayPal is asked to capture — the browser is never
    believed. When the order is paid, `return_url` is the partner's URL to send the browser to. ⛔
    Nothing here decides an order is paid — the capture and the gateway webhook do, as for every order.
    A refusal the payer can act on is a `409` carrying its sentence. A decline answers `200` with
    `status: payment_failed`, its `reason_code`, the `reason_message` for it in `locale`, and the other
    `methods` the order can be paid on.

    Args:
        token (str):
        locale (str | Unset):
        body (StartPartnerPaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPaymentStep
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
            locale=locale,
        )
    ).parsed
