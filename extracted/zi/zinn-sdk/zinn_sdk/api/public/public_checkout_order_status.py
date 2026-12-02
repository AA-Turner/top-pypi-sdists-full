from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_order_status import PublicOrderStatus
from ...models.public_order_status_request import PublicOrderStatusRequest
from ...types import Response


def _get_kwargs(
    *,
    body: PublicOrderStatusRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/checkout/order-status",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicOrderStatus | None:
    if response.status_code == 200:
        response_200 = PublicOrderStatus.from_dict(response.json())

        return response_200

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
) -> Response[Error | PublicOrderStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicOrderStatusRequest,
) -> Response[Error | PublicOrderStatus]:
    """Read a guest order's real payment state back after checkout.

     ORDERCONF-1121. The storefront's order-complete page asks this before it says anything about an
    order, so a buyer whose order is still `pending_payment` is told to finish paying instead of "your
    order is confirmed". Authorised by the `status_token` the checkout returned (never the order id
    alone), sent in the BODY so it stays out of access logs and `Referer`. Reads only: nothing is
    charged, sent or changed. A forged, foreign or unknown token and a missing order are the same `404`.

    Args:
        body (PublicOrderStatusRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicOrderStatus]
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
    body: PublicOrderStatusRequest,
) -> Error | PublicOrderStatus | None:
    """Read a guest order's real payment state back after checkout.

     ORDERCONF-1121. The storefront's order-complete page asks this before it says anything about an
    order, so a buyer whose order is still `pending_payment` is told to finish paying instead of "your
    order is confirmed". Authorised by the `status_token` the checkout returned (never the order id
    alone), sent in the BODY so it stays out of access logs and `Referer`. Reads only: nothing is
    charged, sent or changed. A forged, foreign or unknown token and a missing order are the same `404`.

    Args:
        body (PublicOrderStatusRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicOrderStatus
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicOrderStatusRequest,
) -> Response[Error | PublicOrderStatus]:
    """Read a guest order's real payment state back after checkout.

     ORDERCONF-1121. The storefront's order-complete page asks this before it says anything about an
    order, so a buyer whose order is still `pending_payment` is told to finish paying instead of "your
    order is confirmed". Authorised by the `status_token` the checkout returned (never the order id
    alone), sent in the BODY so it stays out of access logs and `Referer`. Reads only: nothing is
    charged, sent or changed. A forged, foreign or unknown token and a missing order are the same `404`.

    Args:
        body (PublicOrderStatusRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicOrderStatus]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicOrderStatusRequest,
) -> Error | PublicOrderStatus | None:
    """Read a guest order's real payment state back after checkout.

     ORDERCONF-1121. The storefront's order-complete page asks this before it says anything about an
    order, so a buyer whose order is still `pending_payment` is told to finish paying instead of "your
    order is confirmed". Authorised by the `status_token` the checkout returned (never the order id
    alone), sent in the BODY so it stays out of access logs and `Referer`. Reads only: nothing is
    charged, sent or changed. A forged, foreign or unknown token and a missing order are the same `404`.

    Args:
        body (PublicOrderStatusRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicOrderStatus
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
