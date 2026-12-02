from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.certificate_order import CertificateOrder
from ...models.create_certificate_order_request import CreateCertificateOrderRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateCertificateOrderRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/certificates/orders",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CertificateOrder | Error | None:
    if response.status_code == 201:
        response_201 = CertificateOrder.from_dict(response.json())

        return response_201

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
) -> Response[CertificateOrder | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateCertificateOrderRequest,
) -> Response[CertificateOrder | Error]:
    """Start a certificate order. Spends nothing.

     ⭐ **This does NOT buy anything** — `submit` does. The split exists so the refusals a customer can
    act on arrive while they are still on the screen rather than as a failed background job, and so a
    half-filled form can never place an order.

    ⛔ Answers `422` when the product does not cover what was asked for: a wildcard name on a non-
    wildcard certificate, more domains than the **price** includes, a term the authority does not sell,
    or an account not in good standing. Each of those is an order the authority would happily charge for
    and never issue. Requires `billing.payment.manage`.

    Args:
        body (CreateCertificateOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CertificateOrder | Error]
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
    body: CreateCertificateOrderRequest,
) -> CertificateOrder | Error | None:
    """Start a certificate order. Spends nothing.

     ⭐ **This does NOT buy anything** — `submit` does. The split exists so the refusals a customer can
    act on arrive while they are still on the screen rather than as a failed background job, and so a
    half-filled form can never place an order.

    ⛔ Answers `422` when the product does not cover what was asked for: a wildcard name on a non-
    wildcard certificate, more domains than the **price** includes, a term the authority does not sell,
    or an account not in good standing. Each of those is an order the authority would happily charge for
    and never issue. Requires `billing.payment.manage`.

    Args:
        body (CreateCertificateOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CertificateOrder | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateCertificateOrderRequest,
) -> Response[CertificateOrder | Error]:
    """Start a certificate order. Spends nothing.

     ⭐ **This does NOT buy anything** — `submit` does. The split exists so the refusals a customer can
    act on arrive while they are still on the screen rather than as a failed background job, and so a
    half-filled form can never place an order.

    ⛔ Answers `422` when the product does not cover what was asked for: a wildcard name on a non-
    wildcard certificate, more domains than the **price** includes, a term the authority does not sell,
    or an account not in good standing. Each of those is an order the authority would happily charge for
    and never issue. Requires `billing.payment.manage`.

    Args:
        body (CreateCertificateOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CertificateOrder | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateCertificateOrderRequest,
) -> CertificateOrder | Error | None:
    """Start a certificate order. Spends nothing.

     ⭐ **This does NOT buy anything** — `submit` does. The split exists so the refusals a customer can
    act on arrive while they are still on the screen rather than as a failed background job, and so a
    half-filled form can never place an order.

    ⛔ Answers `422` when the product does not cover what was asked for: a wildcard name on a non-
    wildcard certificate, more domains than the **price** includes, a term the authority does not sell,
    or an account not in good standing. Each of those is an order the authority would happily charge for
    and never issue. Requires `billing.payment.manage`.

    Args:
        body (CreateCertificateOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CertificateOrder | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
