from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pay_pal_mandate_confirm_request import PayPalMandateConfirmRequest
from ...models.payment_method import PaymentMethod
from ...types import Response


def _get_kwargs(
    *,
    body: PayPalMandateConfirmRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/payment-methods/paypal/confirm",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PaymentMethod | None:
    if response.status_code == 201:
        response_201 = PaymentMethod.from_dict(response.json())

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
) -> Response[Error | PaymentMethod]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PayPalMandateConfirmRequest,
) -> Response[Error | PaymentMethod]:
    """Finish saving a PayPal account after the buyer approved it.

     Exchanges an approved setup token for the permanent vault token and stores the mandate. The
    organization is read from **PayPal's** answer and must match the caller's, so a setup token
    belonging to another account cannot be attached here.

    Idempotent, and it deliberately races PayPal's `VAULT.PAYMENT-TOKEN.CREATED` webhook: whichever
    arrives first writes the mandate and the other converges on it, so a buyer whose browser never
    returns still ends up with a saved method.

    Args:
        body (PayPalMandateConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentMethod]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PayPalMandateConfirmRequest,
) -> Error | PaymentMethod | None:
    """Finish saving a PayPal account after the buyer approved it.

     Exchanges an approved setup token for the permanent vault token and stores the mandate. The
    organization is read from **PayPal's** answer and must match the caller's, so a setup token
    belonging to another account cannot be attached here.

    Idempotent, and it deliberately races PayPal's `VAULT.PAYMENT-TOKEN.CREATED` webhook: whichever
    arrives first writes the mandate and the other converges on it, so a buyer whose browser never
    returns still ends up with a saved method.

    Args:
        body (PayPalMandateConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentMethod
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PayPalMandateConfirmRequest,
) -> Response[Error | PaymentMethod]:
    """Finish saving a PayPal account after the buyer approved it.

     Exchanges an approved setup token for the permanent vault token and stores the mandate. The
    organization is read from **PayPal's** answer and must match the caller's, so a setup token
    belonging to another account cannot be attached here.

    Idempotent, and it deliberately races PayPal's `VAULT.PAYMENT-TOKEN.CREATED` webhook: whichever
    arrives first writes the mandate and the other converges on it, so a buyer whose browser never
    returns still ends up with a saved method.

    Args:
        body (PayPalMandateConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentMethod]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PayPalMandateConfirmRequest,
) -> Error | PaymentMethod | None:
    """Finish saving a PayPal account after the buyer approved it.

     Exchanges an approved setup token for the permanent vault token and stores the mandate. The
    organization is read from **PayPal's** answer and must match the caller's, so a setup token
    belonging to another account cannot be attached here.

    Idempotent, and it deliberately races PayPal's `VAULT.PAYMENT-TOKEN.CREATED` webhook: whichever
    arrives first writes the mandate and the other converges on it, so a buyer whose browser never
    returns still ends up with a saved method.

    Args:
        body (PayPalMandateConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentMethod
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
