from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_provider_code import PaymentProviderCode
from ...models.payment_provider_test import PaymentProviderTest
from ...models.payment_provider_test_result import PaymentProviderTestResult
from ...types import Response


def _get_kwargs(
    code: PaymentProviderCode,
    *,
    body: PaymentProviderTest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/payment-providers/{code}/test".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaymentProviderTestResult | None:
    if response.status_code == 200:
        response_200 = PaymentProviderTestResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PaymentProviderTestResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: PaymentProviderCode,
    *,
    client: AuthenticatedClient | Client,
    body: PaymentProviderTest,
) -> Response[Error | PaymentProviderTestResult]:
    """Call the provider for real and report what it said (staff).

     Builds the registered driver from the credentials named in the request — falling back to what is
    stored — and performs a cheap **authenticated** read against the provider (Stripe: retrieve the
    balance; PayPal: mint an OAuth token; NOWPayments: list currencies). A saved row is not evidence a
    credential works, so this is the only honest verdict.

    `values` may carry credentials that have not been saved, which is how a key can be tested before it
    is committed to. Requires staff + `billing.payment.manage`.

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        body (PaymentProviderTest): A connection test. `values` may hold credentials that have not
            been saved — testing before storing is the point.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentProviderTestResult]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: PaymentProviderCode,
    *,
    client: AuthenticatedClient | Client,
    body: PaymentProviderTest,
) -> Error | PaymentProviderTestResult | None:
    """Call the provider for real and report what it said (staff).

     Builds the registered driver from the credentials named in the request — falling back to what is
    stored — and performs a cheap **authenticated** read against the provider (Stripe: retrieve the
    balance; PayPal: mint an OAuth token; NOWPayments: list currencies). A saved row is not evidence a
    credential works, so this is the only honest verdict.

    `values` may carry credentials that have not been saved, which is how a key can be tested before it
    is committed to. Requires staff + `billing.payment.manage`.

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        body (PaymentProviderTest): A connection test. `values` may hold credentials that have not
            been saved — testing before storing is the point.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentProviderTestResult
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: PaymentProviderCode,
    *,
    client: AuthenticatedClient | Client,
    body: PaymentProviderTest,
) -> Response[Error | PaymentProviderTestResult]:
    """Call the provider for real and report what it said (staff).

     Builds the registered driver from the credentials named in the request — falling back to what is
    stored — and performs a cheap **authenticated** read against the provider (Stripe: retrieve the
    balance; PayPal: mint an OAuth token; NOWPayments: list currencies). A saved row is not evidence a
    credential works, so this is the only honest verdict.

    `values` may carry credentials that have not been saved, which is how a key can be tested before it
    is committed to. Requires staff + `billing.payment.manage`.

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        body (PaymentProviderTest): A connection test. `values` may hold credentials that have not
            been saved — testing before storing is the point.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentProviderTestResult]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: PaymentProviderCode,
    *,
    client: AuthenticatedClient | Client,
    body: PaymentProviderTest,
) -> Error | PaymentProviderTestResult | None:
    """Call the provider for real and report what it said (staff).

     Builds the registered driver from the credentials named in the request — falling back to what is
    stored — and performs a cheap **authenticated** read against the provider (Stripe: retrieve the
    balance; PayPal: mint an OAuth token; NOWPayments: list currencies). A saved row is not evidence a
    credential works, so this is the only honest verdict.

    `values` may carry credentials that have not been saved, which is how a key can be tested before it
    is committed to. Requires staff + `billing.payment.manage`.

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        body (PaymentProviderTest): A connection test. `values` may hold credentials that have not
            been saved — testing before storing is the point.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentProviderTestResult
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
