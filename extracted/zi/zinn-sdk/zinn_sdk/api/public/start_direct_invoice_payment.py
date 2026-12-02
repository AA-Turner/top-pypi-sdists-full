from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.direct_invoice_payment_start import DirectInvoicePaymentStart
from ...models.error import Error
from ...models.start_direct_invoice_payment_body import StartDirectInvoicePaymentBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    token: str,
    *,
    body: StartDirectInvoicePaymentBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pay/invoices/{token}/checkout".format(
            token=quote(str(token), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DirectInvoicePaymentStart | Error | None:
    if response.status_code == 200:
        response_200 = DirectInvoicePaymentStart.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[DirectInvoicePaymentStart | Error]:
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
    body: StartDirectInvoicePaymentBody | Unset = UNSET,
) -> Response[DirectInvoicePaymentStart | Error]:
    """Start paying an invoice on our checkout. Unauthenticated.

     Joins the platform's ordinary money path at the front. It creates the recipient's lightweight
    account **here and not before** — an order is org-scoped and so is the invoice document its payment
    produces — mints one order for the document (idempotent, so a double tap reaches the same order and
    the same payment intent), and starts the charge on our own gateway.

    The response carries whichever credential the chosen rail needs: `client_token` is a card intent's
    client secret for the browser SDK, `redirect_url` is an approval page for PayPal or a crypto
    invoice. `settled: true` means the total was zero and the order completed with no gateway at all.

    ⛔ Nothing here captures money and nothing here decides an order is paid. The gateway's webhook does
    both, exactly as it does for every other order on the platform.

    ⛔ This link needs no sign-in, so it never charges a payment method the payer org stored earlier, on
    any rail (a saved card, a saved PayPal account), and never draws the org's account credit: the first
    press always answers with the step where the payer presents a payment. A refusal carries its code in
    `error.details[].code` (`field: payment`) and is recorded on the audit log.

    Args:
        token (str):
        body (StartDirectInvoicePaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoicePaymentStart | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartDirectInvoicePaymentBody | Unset = UNSET,
) -> DirectInvoicePaymentStart | Error | None:
    """Start paying an invoice on our checkout. Unauthenticated.

     Joins the platform's ordinary money path at the front. It creates the recipient's lightweight
    account **here and not before** — an order is org-scoped and so is the invoice document its payment
    produces — mints one order for the document (idempotent, so a double tap reaches the same order and
    the same payment intent), and starts the charge on our own gateway.

    The response carries whichever credential the chosen rail needs: `client_token` is a card intent's
    client secret for the browser SDK, `redirect_url` is an approval page for PayPal or a crypto
    invoice. `settled: true` means the total was zero and the order completed with no gateway at all.

    ⛔ Nothing here captures money and nothing here decides an order is paid. The gateway's webhook does
    both, exactly as it does for every other order on the platform.

    ⛔ This link needs no sign-in, so it never charges a payment method the payer org stored earlier, on
    any rail (a saved card, a saved PayPal account), and never draws the org's account credit: the first
    press always answers with the step where the payer presents a payment. A refusal carries its code in
    `error.details[].code` (`field: payment`) and is recorded on the audit log.

    Args:
        token (str):
        body (StartDirectInvoicePaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DirectInvoicePaymentStart | Error
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartDirectInvoicePaymentBody | Unset = UNSET,
) -> Response[DirectInvoicePaymentStart | Error]:
    """Start paying an invoice on our checkout. Unauthenticated.

     Joins the platform's ordinary money path at the front. It creates the recipient's lightweight
    account **here and not before** — an order is org-scoped and so is the invoice document its payment
    produces — mints one order for the document (idempotent, so a double tap reaches the same order and
    the same payment intent), and starts the charge on our own gateway.

    The response carries whichever credential the chosen rail needs: `client_token` is a card intent's
    client secret for the browser SDK, `redirect_url` is an approval page for PayPal or a crypto
    invoice. `settled: true` means the total was zero and the order completed with no gateway at all.

    ⛔ Nothing here captures money and nothing here decides an order is paid. The gateway's webhook does
    both, exactly as it does for every other order on the platform.

    ⛔ This link needs no sign-in, so it never charges a payment method the payer org stored earlier, on
    any rail (a saved card, a saved PayPal account), and never draws the org's account credit: the first
    press always answers with the step where the payer presents a payment. A refusal carries its code in
    `error.details[].code` (`field: payment`) and is recorded on the audit log.

    Args:
        token (str):
        body (StartDirectInvoicePaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoicePaymentStart | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartDirectInvoicePaymentBody | Unset = UNSET,
) -> DirectInvoicePaymentStart | Error | None:
    """Start paying an invoice on our checkout. Unauthenticated.

     Joins the platform's ordinary money path at the front. It creates the recipient's lightweight
    account **here and not before** — an order is org-scoped and so is the invoice document its payment
    produces — mints one order for the document (idempotent, so a double tap reaches the same order and
    the same payment intent), and starts the charge on our own gateway.

    The response carries whichever credential the chosen rail needs: `client_token` is a card intent's
    client secret for the browser SDK, `redirect_url` is an approval page for PayPal or a crypto
    invoice. `settled: true` means the total was zero and the order completed with no gateway at all.

    ⛔ Nothing here captures money and nothing here decides an order is paid. The gateway's webhook does
    both, exactly as it does for every other order on the platform.

    ⛔ This link needs no sign-in, so it never charges a payment method the payer org stored earlier, on
    any rail (a saved card, a saved PayPal account), and never draws the org's account credit: the first
    press always answers with the step where the payer presents a payment. A refusal carries its code in
    `error.details[].code` (`field: payment`) and is recorded on the audit log.

    Args:
        token (str):
        body (StartDirectInvoicePaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DirectInvoicePaymentStart | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
        )
    ).parsed
