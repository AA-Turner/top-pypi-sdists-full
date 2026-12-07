from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    order_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/orders/{order_id}/confirmation".format(
            order_id=quote(str(order_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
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
    locale: str | Unset = UNSET,
) -> Response[Error]:
    """Download a paid free order's confirmation as a PDF.

     P7-268: an order that bills nothing (a zero-priced plan, a 100% coupon) is never invoiced, so no
    invoice number is used for it. This is the document a customer keeps for their records instead:
    titled as an order confirmation, marked paid, numbered by the order reference and never by an
    invoice number, with no seller VAT number. Rendered on request and never stored, in the requested or
    the account's language (bounded by the provider's languages, as the invoice PDF is).

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | None:
    """Download a paid free order's confirmation as a PDF.

     P7-268: an order that bills nothing (a zero-priced plan, a 100% coupon) is never invoiced, so no
    invoice number is used for it. This is the document a customer keeps for their records instead:
    titled as an order confirmation, marked paid, numbered by the order reference and never by an
    invoice number, with no seller VAT number. Rendered on request and never stored, in the requested or
    the account's language (bounded by the provider's languages, as the invoice PDF is).

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error]:
    """Download a paid free order's confirmation as a PDF.

     P7-268: an order that bills nothing (a zero-priced plan, a 100% coupon) is never invoiced, so no
    invoice number is used for it. This is the document a customer keeps for their records instead:
    titled as an order confirmation, marked paid, numbered by the order reference and never by an
    invoice number, with no seller VAT number. Rendered on request and never stored, in the requested or
    the account's language (bounded by the provider's languages, as the invoice PDF is).

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | None:
    """Download a paid free order's confirmation as a PDF.

     P7-268: an order that bills nothing (a zero-priced plan, a 100% coupon) is never invoiced, so no
    invoice number is used for it. This is the document a customer keeps for their records instead:
    titled as an order confirmation, marked paid, numbered by the order reference and never by an
    invoice number, with no seller VAT number. Rendered on request and never stored, in the requested or
    the account's language (bounded by the provider's languages, as the invoice PDF is).

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            locale=locale,
        )
    ).parsed
