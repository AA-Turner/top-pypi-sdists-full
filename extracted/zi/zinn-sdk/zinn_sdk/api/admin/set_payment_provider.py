from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_provider import PaymentProvider
from ...models.payment_provider_code import PaymentProviderCode
from ...models.payment_provider_write import PaymentProviderWrite
from ...types import Response


def _get_kwargs(
    code: PaymentProviderCode,
    *,
    body: PaymentProviderWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/payment-providers/{code}".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaymentProvider | None:
    if response.status_code == 200:
        response_200 = PaymentProvider.from_dict(response.json())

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
) -> Response[Error | PaymentProvider]:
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
    body: PaymentProviderWrite,
) -> Response[Error | PaymentProvider]:
    """Install or rotate a merchant account (staff).

     Stores one provider's credentials. Secret fields are written to **Vault** under
    `platform/payments/{code}/{mode}`; the row keeps the pointer, the non-secret values and a four-
    character hint.

    **A field that is absent is left alone**, so rotating one key does not require re-typing the others.
    A field submitted blank is cleared.

    A provider can be saved incomplete but not **enabled** incomplete: enabling one whose required
    fields are unset is a 422, because an enabled Stripe with no webhook signing secret charges cards
    and never settles the orders.

    At most one mode is enabled per provider; enabling one stands the other down in the same
    transaction. Requires staff + `billing.payment.manage`. Audit-logged with the key **names** written,
    never their values.

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        body (PaymentProviderWrite): An operator saving one provider. Keys in `values` are the
            catalogue's field keys; a key that is **absent** is left unchanged, and a key submitted
            **blank** is cleared.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentProvider]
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
    body: PaymentProviderWrite,
) -> Error | PaymentProvider | None:
    """Install or rotate a merchant account (staff).

     Stores one provider's credentials. Secret fields are written to **Vault** under
    `platform/payments/{code}/{mode}`; the row keeps the pointer, the non-secret values and a four-
    character hint.

    **A field that is absent is left alone**, so rotating one key does not require re-typing the others.
    A field submitted blank is cleared.

    A provider can be saved incomplete but not **enabled** incomplete: enabling one whose required
    fields are unset is a 422, because an enabled Stripe with no webhook signing secret charges cards
    and never settles the orders.

    At most one mode is enabled per provider; enabling one stands the other down in the same
    transaction. Requires staff + `billing.payment.manage`. Audit-logged with the key **names** written,
    never their values.

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        body (PaymentProviderWrite): An operator saving one provider. Keys in `values` are the
            catalogue's field keys; a key that is **absent** is left unchanged, and a key submitted
            **blank** is cleared.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentProvider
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
    body: PaymentProviderWrite,
) -> Response[Error | PaymentProvider]:
    """Install or rotate a merchant account (staff).

     Stores one provider's credentials. Secret fields are written to **Vault** under
    `platform/payments/{code}/{mode}`; the row keeps the pointer, the non-secret values and a four-
    character hint.

    **A field that is absent is left alone**, so rotating one key does not require re-typing the others.
    A field submitted blank is cleared.

    A provider can be saved incomplete but not **enabled** incomplete: enabling one whose required
    fields are unset is a 422, because an enabled Stripe with no webhook signing secret charges cards
    and never settles the orders.

    At most one mode is enabled per provider; enabling one stands the other down in the same
    transaction. Requires staff + `billing.payment.manage`. Audit-logged with the key **names** written,
    never their values.

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        body (PaymentProviderWrite): An operator saving one provider. Keys in `values` are the
            catalogue's field keys; a key that is **absent** is left unchanged, and a key submitted
            **blank** is cleared.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentProvider]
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
    body: PaymentProviderWrite,
) -> Error | PaymentProvider | None:
    """Install or rotate a merchant account (staff).

     Stores one provider's credentials. Secret fields are written to **Vault** under
    `platform/payments/{code}/{mode}`; the row keeps the pointer, the non-secret values and a four-
    character hint.

    **A field that is absent is left alone**, so rotating one key does not require re-typing the others.
    A field submitted blank is cleared.

    A provider can be saved incomplete but not **enabled** incomplete: enabling one whose required
    fields are unset is a 422, because an enabled Stripe with no webhook signing secret charges cards
    and never settles the orders.

    At most one mode is enabled per provider; enabling one stands the other down in the same
    transaction. Requires staff + `billing.payment.manage`. Audit-logged with the key **names** written,
    never their values.

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        body (PaymentProviderWrite): An operator saving one provider. Keys in `values` are the
            catalogue's field keys; a key that is **absent** is left unchanged, and a key submitted
            **blank** is cleared.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentProvider
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
