from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.confirm_direct_invoice_payment_body import ConfirmDirectInvoicePaymentBody
from ...models.direct_invoice_payment_start import DirectInvoicePaymentStart
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    token: str,
    *,
    body: ConfirmDirectInvoicePaymentBody,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pay/invoices/{token}/confirm".format(
            token=quote(str(token), safe=""),
        ),
        "params": params,
    }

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
    body: ConfirmDirectInvoicePaymentBody,
    locale: str | Unset = UNSET,
) -> Response[DirectInvoicePaymentStart | Error]:
    """The payer entered a card — record it and take the money. Unauthenticated.

     The second half of a two-step that cannot be collapsed into one. The card rail of `/checkout` always
    answers with a **SetupIntent** (`status: setup_required`, nothing charged), whether or not the
    payer's organization already has a saved card: this link is public, so a saved card is never charged
    from it. The payer confirms the intent in the browser and lands here; this records the mandate and
    charges ONLY that card (never a saved one, and never another saved one after this card is declined).

    Charging on the first call instead would put a failed payment on the order — this platform
    classifies a mandate-less charge as *nothing was presented* — and the capture webhook refuses to
    settle one of those, so the money would be taken and never recorded.

    `setup_intent_id` is an id and not a credential. The mandate behind it is re-read from the gateway
    and refused unless the gateway itself says it belongs to this invoice's payer, so holding one pay
    link cannot attach a stranger's saved card. It must also be the intent THIS link opened (an intent
    of the same organization opened elsewhere is refused with the same `409`), and it must have
    succeeded at the gateway: an intent still awaiting authentication is not a card yet and nothing is
    recorded or charged.

    A second press while the first charge still waits on the bank's 3-D Secure check sends the gateway
    no second charge, and answers `requires_action` with the SAME pending PaymentIntent's `client_token`
    (re-read from the stored intent), so a payer who closed the bank sheet can reopen it.

    A declined card answers `200` with `status: failed`, a classified `reason_code`, a `reason_message`
    in the `locale` language (never the vendor's text) and the other `methods` this invoice can be paid
    on, so the page can say why and offer another way.

    Args:
        token (str):
        locale (str | Unset):
        body (ConfirmDirectInvoicePaymentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoicePaymentStart | Error]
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
    body: ConfirmDirectInvoicePaymentBody,
    locale: str | Unset = UNSET,
) -> DirectInvoicePaymentStart | Error | None:
    """The payer entered a card — record it and take the money. Unauthenticated.

     The second half of a two-step that cannot be collapsed into one. The card rail of `/checkout` always
    answers with a **SetupIntent** (`status: setup_required`, nothing charged), whether or not the
    payer's organization already has a saved card: this link is public, so a saved card is never charged
    from it. The payer confirms the intent in the browser and lands here; this records the mandate and
    charges ONLY that card (never a saved one, and never another saved one after this card is declined).

    Charging on the first call instead would put a failed payment on the order — this platform
    classifies a mandate-less charge as *nothing was presented* — and the capture webhook refuses to
    settle one of those, so the money would be taken and never recorded.

    `setup_intent_id` is an id and not a credential. The mandate behind it is re-read from the gateway
    and refused unless the gateway itself says it belongs to this invoice's payer, so holding one pay
    link cannot attach a stranger's saved card. It must also be the intent THIS link opened (an intent
    of the same organization opened elsewhere is refused with the same `409`), and it must have
    succeeded at the gateway: an intent still awaiting authentication is not a card yet and nothing is
    recorded or charged.

    A second press while the first charge still waits on the bank's 3-D Secure check sends the gateway
    no second charge, and answers `requires_action` with the SAME pending PaymentIntent's `client_token`
    (re-read from the stored intent), so a payer who closed the bank sheet can reopen it.

    A declined card answers `200` with `status: failed`, a classified `reason_code`, a `reason_message`
    in the `locale` language (never the vendor's text) and the other `methods` this invoice can be paid
    on, so the page can say why and offer another way.

    Args:
        token (str):
        locale (str | Unset):
        body (ConfirmDirectInvoicePaymentBody):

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
        locale=locale,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmDirectInvoicePaymentBody,
    locale: str | Unset = UNSET,
) -> Response[DirectInvoicePaymentStart | Error]:
    """The payer entered a card — record it and take the money. Unauthenticated.

     The second half of a two-step that cannot be collapsed into one. The card rail of `/checkout` always
    answers with a **SetupIntent** (`status: setup_required`, nothing charged), whether or not the
    payer's organization already has a saved card: this link is public, so a saved card is never charged
    from it. The payer confirms the intent in the browser and lands here; this records the mandate and
    charges ONLY that card (never a saved one, and never another saved one after this card is declined).

    Charging on the first call instead would put a failed payment on the order — this platform
    classifies a mandate-less charge as *nothing was presented* — and the capture webhook refuses to
    settle one of those, so the money would be taken and never recorded.

    `setup_intent_id` is an id and not a credential. The mandate behind it is re-read from the gateway
    and refused unless the gateway itself says it belongs to this invoice's payer, so holding one pay
    link cannot attach a stranger's saved card. It must also be the intent THIS link opened (an intent
    of the same organization opened elsewhere is refused with the same `409`), and it must have
    succeeded at the gateway: an intent still awaiting authentication is not a card yet and nothing is
    recorded or charged.

    A second press while the first charge still waits on the bank's 3-D Secure check sends the gateway
    no second charge, and answers `requires_action` with the SAME pending PaymentIntent's `client_token`
    (re-read from the stored intent), so a payer who closed the bank sheet can reopen it.

    A declined card answers `200` with `status: failed`, a classified `reason_code`, a `reason_message`
    in the `locale` language (never the vendor's text) and the other `methods` this invoice can be paid
    on, so the page can say why and offer another way.

    Args:
        token (str):
        locale (str | Unset):
        body (ConfirmDirectInvoicePaymentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoicePaymentStart | Error]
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
    body: ConfirmDirectInvoicePaymentBody,
    locale: str | Unset = UNSET,
) -> DirectInvoicePaymentStart | Error | None:
    """The payer entered a card — record it and take the money. Unauthenticated.

     The second half of a two-step that cannot be collapsed into one. The card rail of `/checkout` always
    answers with a **SetupIntent** (`status: setup_required`, nothing charged), whether or not the
    payer's organization already has a saved card: this link is public, so a saved card is never charged
    from it. The payer confirms the intent in the browser and lands here; this records the mandate and
    charges ONLY that card (never a saved one, and never another saved one after this card is declined).

    Charging on the first call instead would put a failed payment on the order — this platform
    classifies a mandate-less charge as *nothing was presented* — and the capture webhook refuses to
    settle one of those, so the money would be taken and never recorded.

    `setup_intent_id` is an id and not a credential. The mandate behind it is re-read from the gateway
    and refused unless the gateway itself says it belongs to this invoice's payer, so holding one pay
    link cannot attach a stranger's saved card. It must also be the intent THIS link opened (an intent
    of the same organization opened elsewhere is refused with the same `409`), and it must have
    succeeded at the gateway: an intent still awaiting authentication is not a card yet and nothing is
    recorded or charged.

    A second press while the first charge still waits on the bank's 3-D Secure check sends the gateway
    no second charge, and answers `requires_action` with the SAME pending PaymentIntent's `client_token`
    (re-read from the stored intent), so a payer who closed the bank sheet can reopen it.

    A declined card answers `200` with `status: failed`, a classified `reason_code`, a `reason_message`
    in the `locale` language (never the vendor's text) and the other `methods` this invoice can be paid
    on, so the page can say why and offer another way.

    Args:
        token (str):
        locale (str | Unset):
        body (ConfirmDirectInvoicePaymentBody):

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
            locale=locale,
        )
    ).parsed
