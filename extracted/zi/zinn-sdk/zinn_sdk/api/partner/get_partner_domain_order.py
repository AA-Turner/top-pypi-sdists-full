from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_order import PartnerOrder
from ...types import Response


def _get_kwargs(
    external_id: str,
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/customers/{external_id}/domain-orders/{order_id}".format(
            external_id=quote(str(external_id), safe=""),
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PartnerOrder | None:
    if response.status_code == 200:
        response_200 = PartnerOrder.from_dict(response.json())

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
) -> Response[Error | PartnerOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerOrder]:
    """Read one of your customer's domain orders, and each domain it became.

     The authoritative state of an order you placed — its status, and for every line the domain's own
    status, nameservers and expiry once provisioning has created it (`domain` is `null` until then). An
    order of another customer, of another partner, or one the customer placed themselves is a `404`.
    There is no `pay_url` here: the link is shown once, when the order is placed. Requires
    `partner.domains`.

    Args:
        external_id (str):
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        order_id=order_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerOrder | None:
    """Read one of your customer's domain orders, and each domain it became.

     The authoritative state of an order you placed — its status, and for every line the domain's own
    status, nameservers and expiry once provisioning has created it (`domain` is `null` until then). An
    order of another customer, of another partner, or one the customer placed themselves is a `404`.
    There is no `pay_url` here: the link is shown once, when the order is placed. Requires
    `partner.domains`.

    Args:
        external_id (str):
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerOrder
    """

    return sync_detailed(
        external_id=external_id,
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerOrder]:
    """Read one of your customer's domain orders, and each domain it became.

     The authoritative state of an order you placed — its status, and for every line the domain's own
    status, nameservers and expiry once provisioning has created it (`domain` is `null` until then). An
    order of another customer, of another partner, or one the customer placed themselves is a `404`.
    There is no `pay_url` here: the link is shown once, when the order is placed. Requires
    `partner.domains`.

    Args:
        external_id (str):
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        order_id=order_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerOrder | None:
    """Read one of your customer's domain orders, and each domain it became.

     The authoritative state of an order you placed — its status, and for every line the domain's own
    status, nameservers and expiry once provisioning has created it (`domain` is `null` until then). An
    order of another customer, of another partner, or one the customer placed themselves is a `404`.
    There is no `pay_url` here: the link is shown once, when the order is placed. Requires
    `partner.domains`.

    Args:
        external_id (str):
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerOrder
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            order_id=order_id,
            client=client,
        )
    ).parsed
