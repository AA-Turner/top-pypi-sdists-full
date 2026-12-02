from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_payment import PartnerPayment
from ...types import UNSET, Response, Unset


def _get_kwargs(
    token: str,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/pay/partner/{token}".format(
            token=quote(str(token), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PartnerPayment | None:
    if response.status_code == 200:
        response_200 = PartnerPayment.from_dict(response.json())

        return response_200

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
) -> Response[Error | PartnerPayment]:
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
    locale: str | Unset = UNSET,
) -> Response[Error | PartnerPayment]:
    """A partner's domain order, for the customer paying it. Unauthenticated.

     **No authentication and no session.** The token in the path is the whole authorisation and it
    reaches exactly one order that a partner placed. Returns the lines, subtotal, tax, total, currency,
    the payment rails on offer, the partner's display name and the two exits (`cancel_url` while
    payable, `return_url` once paid) — nothing about the tenancy. Labels arrive translated for `locale`.
    An unknown, malformed, expired, cancelled or used link answers the same `404` sentence; a paid link
    can still be read for 30 minutes.

    Args:
        token (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPayment]
    """

    kwargs = _get_kwargs(
        token=token,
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
    locale: str | Unset = UNSET,
) -> Error | PartnerPayment | None:
    """A partner's domain order, for the customer paying it. Unauthenticated.

     **No authentication and no session.** The token in the path is the whole authorisation and it
    reaches exactly one order that a partner placed. Returns the lines, subtotal, tax, total, currency,
    the payment rails on offer, the partner's display name and the two exits (`cancel_url` while
    payable, `return_url` once paid) — nothing about the tenancy. Labels arrive translated for `locale`.
    An unknown, malformed, expired, cancelled or used link answers the same `404` sentence; a paid link
    can still be read for 30 minutes.

    Args:
        token (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPayment
    """

    return sync_detailed(
        token=token,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | PartnerPayment]:
    """A partner's domain order, for the customer paying it. Unauthenticated.

     **No authentication and no session.** The token in the path is the whole authorisation and it
    reaches exactly one order that a partner placed. Returns the lines, subtotal, tax, total, currency,
    the payment rails on offer, the partner's display name and the two exits (`cancel_url` while
    payable, `return_url` once paid) — nothing about the tenancy. Labels arrive translated for `locale`.
    An unknown, malformed, expired, cancelled or used link answers the same `404` sentence; a paid link
    can still be read for 30 minutes.

    Args:
        token (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPayment]
    """

    kwargs = _get_kwargs(
        token=token,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | PartnerPayment | None:
    """A partner's domain order, for the customer paying it. Unauthenticated.

     **No authentication and no session.** The token in the path is the whole authorisation and it
    reaches exactly one order that a partner placed. Returns the lines, subtotal, tax, total, currency,
    the payment rails on offer, the partner's display name and the two exits (`cancel_url` while
    payable, `return_url` once paid) — nothing about the tenancy. Labels arrive translated for `locale`.
    An unknown, malformed, expired, cancelled or used link answers the same `404` sentence; a paid link
    can still be read for 30 minutes.

    Args:
        token (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPayment
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            locale=locale,
        )
    ).parsed
