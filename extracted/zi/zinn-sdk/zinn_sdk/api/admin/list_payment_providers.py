from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_provider import PaymentProvider
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/payment-providers",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | list[PaymentProvider] | None:
    if response.status_code == 200:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = PaymentProvider.from_dict(response_200_item_data)

            response_200.append(response_200_item)

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | list[PaymentProvider]]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | list[PaymentProvider]]:
    """Every payment gateway, what to paste into it, and whether it works (staff).

     Returns each provider with its **field catalogue** — what every setting is, where in that provider's
    own dashboard to find it, and whether it is a secret — plus the webhook URL to register, the events
    to subscribe to, and the verdict of the last "Test connection".

    The webhook URL is an **output**, built from the host this request arrived on, so it is by
    construction the URL that reaches this engine.

    Secret fields come back as a four-character hint (`…4242`) and never as a value. Requires staff +
    `billing.payment.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | list[PaymentProvider]]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | list[PaymentProvider] | None:
    """Every payment gateway, what to paste into it, and whether it works (staff).

     Returns each provider with its **field catalogue** — what every setting is, where in that provider's
    own dashboard to find it, and whether it is a secret — plus the webhook URL to register, the events
    to subscribe to, and the verdict of the last "Test connection".

    The webhook URL is an **output**, built from the host this request arrived on, so it is by
    construction the URL that reaches this engine.

    Secret fields come back as a four-character hint (`…4242`) and never as a value. Requires staff +
    `billing.payment.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | list[PaymentProvider]
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | list[PaymentProvider]]:
    """Every payment gateway, what to paste into it, and whether it works (staff).

     Returns each provider with its **field catalogue** — what every setting is, where in that provider's
    own dashboard to find it, and whether it is a secret — plus the webhook URL to register, the events
    to subscribe to, and the verdict of the last "Test connection".

    The webhook URL is an **output**, built from the host this request arrived on, so it is by
    construction the URL that reaches this engine.

    Secret fields come back as a four-character hint (`…4242`) and never as a value. Requires staff +
    `billing.payment.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | list[PaymentProvider]]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | list[PaymentProvider] | None:
    """Every payment gateway, what to paste into it, and whether it works (staff).

     Returns each provider with its **field catalogue** — what every setting is, where in that provider's
    own dashboard to find it, and whether it is a secret — plus the webhook URL to register, the events
    to subscribe to, and the verdict of the last "Test connection".

    The webhook URL is an **output**, built from the host this request arrived on, so it is by
    construction the URL that reaches this engine.

    Secret fields come back as a four-character hint (`…4242`) and never as a value. Requires staff +
    `billing.payment.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | list[PaymentProvider]
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
