from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pro_discount_code_request import ProDiscountCodeRequest
from ...models.pro_discount_issued import ProDiscountIssued
from ...types import UNSET, Response, Unset


def _get_kwargs(
    product: str,
    *,
    body: ProDiscountCodeRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pro-discounts/{product}/code".format(
            product=quote(str(product), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProDiscountIssued | None:
    if response.status_code == 200:
        response_200 = ProDiscountIssued.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ProDiscountIssued.from_dict(response.json())

        return response_201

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
) -> Response[Error | ProDiscountIssued]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    product: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProDiscountCodeRequest | Unset = UNSET,
) -> Response[Error | ProDiscountIssued]:
    """Your personal code for one Pro plugin — created on first ask, the same one after.

     Returns your personal, single-use code for `product` and a checkout link with it already applied.
    The first call creates it (`201`); asking again while it is valid and unused returns the same code
    (`200`). A code lasts 30 days; after an unused expiry a new one is issued. Once a code has been
    used, no other is ever issued for that plugin — the discount is on the first payment only, and
    renewals are at the normal price.

    Requires `billing.view`. `403` when the account does not qualify, `404` when the plugin has no
    discount, `409` when it has already been used, `503` when the store could not be reached (nothing is
    created). Rate-limited.

    Args:
        product (str):
        body (ProDiscountCodeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProDiscountIssued]
    """

    kwargs = _get_kwargs(
        product=product,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    product: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProDiscountCodeRequest | Unset = UNSET,
) -> Error | ProDiscountIssued | None:
    """Your personal code for one Pro plugin — created on first ask, the same one after.

     Returns your personal, single-use code for `product` and a checkout link with it already applied.
    The first call creates it (`201`); asking again while it is valid and unused returns the same code
    (`200`). A code lasts 30 days; after an unused expiry a new one is issued. Once a code has been
    used, no other is ever issued for that plugin — the discount is on the first payment only, and
    renewals are at the normal price.

    Requires `billing.view`. `403` when the account does not qualify, `404` when the plugin has no
    discount, `409` when it has already been used, `503` when the store could not be reached (nothing is
    created). Rate-limited.

    Args:
        product (str):
        body (ProDiscountCodeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProDiscountIssued
    """

    return sync_detailed(
        product=product,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    product: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProDiscountCodeRequest | Unset = UNSET,
) -> Response[Error | ProDiscountIssued]:
    """Your personal code for one Pro plugin — created on first ask, the same one after.

     Returns your personal, single-use code for `product` and a checkout link with it already applied.
    The first call creates it (`201`); asking again while it is valid and unused returns the same code
    (`200`). A code lasts 30 days; after an unused expiry a new one is issued. Once a code has been
    used, no other is ever issued for that plugin — the discount is on the first payment only, and
    renewals are at the normal price.

    Requires `billing.view`. `403` when the account does not qualify, `404` when the plugin has no
    discount, `409` when it has already been used, `503` when the store could not be reached (nothing is
    created). Rate-limited.

    Args:
        product (str):
        body (ProDiscountCodeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProDiscountIssued]
    """

    kwargs = _get_kwargs(
        product=product,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    product: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProDiscountCodeRequest | Unset = UNSET,
) -> Error | ProDiscountIssued | None:
    """Your personal code for one Pro plugin — created on first ask, the same one after.

     Returns your personal, single-use code for `product` and a checkout link with it already applied.
    The first call creates it (`201`); asking again while it is valid and unused returns the same code
    (`200`). A code lasts 30 days; after an unused expiry a new one is issued. Once a code has been
    used, no other is ever issued for that plugin — the discount is on the first payment only, and
    renewals are at the normal price.

    Requires `billing.view`. `403` when the account does not qualify, `404` when the plugin has no
    discount, `409` when it has already been used, `503` when the store could not be reached (nothing is
    created). Rate-limited.

    Args:
        product (str):
        body (ProDiscountCodeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProDiscountIssued
    """

    return (
        await asyncio_detailed(
            product=product,
            client=client,
            body=body,
        )
    ).parsed
