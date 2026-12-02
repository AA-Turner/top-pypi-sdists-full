from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/payment-step-abandoned".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Tell staff the customer left an in-place payment step without paying.

     Q225. Called when a customer closes the on-session payment step of a one-click purchase
    (`PaymentStep`) without paying. It moves no money and changes no status — the order stays payable
    from Billing and nothing was declined — and raises the staff alert *"Checkout abandoned at payment"*
    **once per order**, never for one of our own internal or test organisations.

    Always `204`: an order that is paid, not a one-click purchase, or already reported is simply nothing
    to tell anyone.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Tell staff the customer left an in-place payment step without paying.

     Q225. Called when a customer closes the on-session payment step of a one-click purchase
    (`PaymentStep`) without paying. It moves no money and changes no status — the order stays payable
    from Billing and nothing was declined — and raises the staff alert *"Checkout abandoned at payment"*
    **once per order**, never for one of our own internal or test organisations.

    Always `204`: an order that is paid, not a one-click purchase, or already reported is simply nothing
    to tell anyone.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Tell staff the customer left an in-place payment step without paying.

     Q225. Called when a customer closes the on-session payment step of a one-click purchase
    (`PaymentStep`) without paying. It moves no money and changes no status — the order stays payable
    from Billing and nothing was declined — and raises the staff alert *"Checkout abandoned at payment"*
    **once per order**, never for one of our own internal or test organisations.

    Always `204`: an order that is paid, not a one-click purchase, or already reported is simply nothing
    to tell anyone.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Tell staff the customer left an in-place payment step without paying.

     Q225. Called when a customer closes the on-session payment step of a one-click purchase
    (`PaymentStep`) without paying. It moves no money and changes no status — the order stays payable
    from Billing and nothing was declined — and raises the staff alert *"Checkout abandoned at payment"*
    **once per order**, never for one of our own internal or test organisations.

    Always `204`: an order that is paid, not a one-click purchase, or already reported is simply nothing
    to tell anyone.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
        )
    ).parsed
