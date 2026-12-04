from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_price_list import ResellerPriceList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params["interval"] = interval

    params["locale"] = locale

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/reseller/prices",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerPriceList | None:
    if response.status_code == 200:
        response_200 = ResellerPriceList.from_dict(response.json())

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
) -> Response[Error | ResellerPriceList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerPriceList]:
    """Your price list — what YOUR clients pay.

     Every sellable plan, not only the rows you have authored, with Zinn®'s list price and your wholesale
    cost alongside so the margin is visible without a second request. `price_source` says whether a
    number is yours (`price_list`) or derived from list by your default markup (`markup`). Requires
    `reseller.view`.

    Args:
        currency (str | Unset):
        interval (str | Unset):
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerPriceList]
    """

    kwargs = _get_kwargs(
        currency=currency,
        interval=interval,
        locale=locale,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerPriceList | None:
    """Your price list — what YOUR clients pay.

     Every sellable plan, not only the rows you have authored, with Zinn®'s list price and your wholesale
    cost alongside so the margin is visible without a second request. `price_source` says whether a
    number is yours (`price_list`) or derived from list by your default markup (`markup`). Requires
    `reseller.view`.

    Args:
        currency (str | Unset):
        interval (str | Unset):
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerPriceList
    """

    return sync_detailed(
        client=client,
        currency=currency,
        interval=interval,
        locale=locale,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerPriceList]:
    """Your price list — what YOUR clients pay.

     Every sellable plan, not only the rows you have authored, with Zinn®'s list price and your wholesale
    cost alongside so the margin is visible without a second request. `price_source` says whether a
    number is yours (`price_list`) or derived from list by your default markup (`markup`). Requires
    `reseller.view`.

    Args:
        currency (str | Unset):
        interval (str | Unset):
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerPriceList]
    """

    kwargs = _get_kwargs(
        currency=currency,
        interval=interval,
        locale=locale,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerPriceList | None:
    """Your price list — what YOUR clients pay.

     Every sellable plan, not only the rows you have authored, with Zinn®'s list price and your wholesale
    cost alongside so the margin is visible without a second request. `price_source` says whether a
    number is yours (`price_list`) or derived from list by your default markup (`markup`). Requires
    `reseller.view`.

    Args:
        currency (str | Unset):
        interval (str | Unset):
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerPriceList
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            interval=interval,
            locale=locale,
            org_id=org_id,
        )
    ).parsed
