from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_pro_discount_code_request import PartnerProDiscountCodeRequest
from ...models.partner_pro_discount_issued import PartnerProDiscountIssued
from ...types import Response


def _get_kwargs(
    *,
    body: PartnerProDiscountCodeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/pro-discount-codes",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerProDiscountIssued | None:
    if response.status_code == 200:
        response_200 = PartnerProDiscountIssued.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = PartnerProDiscountIssued.from_dict(response.json())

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
) -> Response[Error | PartnerProDiscountIssued]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerProDiscountCodeRequest,
) -> Response[Error | PartnerProDiscountIssued]:
    """One of your hosting customers' personal code for a Pro plugin.

     Returns the customer's personal, single-use code for `product` and a checkout link with it applied —
    created on the first call (`201`), the same code on later calls while it is valid and unused
    (`200`). Codes last 30 days; after an unused expiry a new one is issued; after a redemption none
    ever is (`409`). The discount is on the first payment only.

    ⛔ `hosting_in_good_standing` is YOUR assertion, made on every call, that this customer holds a paid
    hosting plan in good standing with you right now. V2 cannot see your billing, so it relies on it;
    `false` is refused (`403`) and an omitted field is a `422`, never a yes. Requires `partner.domains`.
    Rate-limited.

    Args:
        body (PartnerProDiscountCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerProDiscountIssued]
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
    body: PartnerProDiscountCodeRequest,
) -> Error | PartnerProDiscountIssued | None:
    """One of your hosting customers' personal code for a Pro plugin.

     Returns the customer's personal, single-use code for `product` and a checkout link with it applied —
    created on the first call (`201`), the same code on later calls while it is valid and unused
    (`200`). Codes last 30 days; after an unused expiry a new one is issued; after a redemption none
    ever is (`409`). The discount is on the first payment only.

    ⛔ `hosting_in_good_standing` is YOUR assertion, made on every call, that this customer holds a paid
    hosting plan in good standing with you right now. V2 cannot see your billing, so it relies on it;
    `false` is refused (`403`) and an omitted field is a `422`, never a yes. Requires `partner.domains`.
    Rate-limited.

    Args:
        body (PartnerProDiscountCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerProDiscountIssued
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerProDiscountCodeRequest,
) -> Response[Error | PartnerProDiscountIssued]:
    """One of your hosting customers' personal code for a Pro plugin.

     Returns the customer's personal, single-use code for `product` and a checkout link with it applied —
    created on the first call (`201`), the same code on later calls while it is valid and unused
    (`200`). Codes last 30 days; after an unused expiry a new one is issued; after a redemption none
    ever is (`409`). The discount is on the first payment only.

    ⛔ `hosting_in_good_standing` is YOUR assertion, made on every call, that this customer holds a paid
    hosting plan in good standing with you right now. V2 cannot see your billing, so it relies on it;
    `false` is refused (`403`) and an omitted field is a `422`, never a yes. Requires `partner.domains`.
    Rate-limited.

    Args:
        body (PartnerProDiscountCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerProDiscountIssued]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerProDiscountCodeRequest,
) -> Error | PartnerProDiscountIssued | None:
    """One of your hosting customers' personal code for a Pro plugin.

     Returns the customer's personal, single-use code for `product` and a checkout link with it applied —
    created on the first call (`201`), the same code on later calls while it is valid and unused
    (`200`). Codes last 30 days; after an unused expiry a new one is issued; after a redemption none
    ever is (`409`). The discount is on the first payment only.

    ⛔ `hosting_in_good_standing` is YOUR assertion, made on every call, that this customer holds a paid
    hosting plan in good standing with you right now. V2 cannot see your billing, so it relies on it;
    `false` is refused (`403`) and an omitted field is a `422`, never a yes. Requires `partner.domains`.
    Rate-limited.

    Args:
        body (PartnerProDiscountCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerProDiscountIssued
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
