from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_visibility_products_body import SetVisibilityProductsBody
from ...models.visibility_target import VisibilityTarget
from ...types import Response


def _get_kwargs(
    target_id: UUID,
    *,
    body: SetVisibilityProductsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/visibility/targets/{target_id}/products".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilityTarget | None:
    if response.status_code == 200:
        response_200 = VisibilityTarget.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VisibilityTarget]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityProductsBody,
) -> Response[Error | VisibilityTarget]:
    """Set the products to price-track, and the seller names to look for.

     The products and the merchant names are set together because they are only useful together. With
    products and no seller name we can read the shelf and list who is on it, but we cannot say whether
    the customer is one of them — the audit reports `product_seller_unknown` and the score is `null`,
    which is honest rather than a claim that they are missing from Google Shopping.

    Nothing infers a seller name from the customer's domain. Measured against a live Google Shopping
    response: every listing carries a `seller` name and a **null** `domain`, so a near-match on a
    trading name is the only thing a guess could use — and a wrong one would report a stranger's price
    as the customer's own, on a screen they pay for, with nothing downstream able to detect it.

    Sending more products than the plan allows is refused with `422` naming the allowance. It is **not**
    truncated: silently auditing the first ten of two hundred reads as a complete list on the very
    screen the customer checks.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityProductsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityProductsBody,
) -> Error | VisibilityTarget | None:
    """Set the products to price-track, and the seller names to look for.

     The products and the merchant names are set together because they are only useful together. With
    products and no seller name we can read the shelf and list who is on it, but we cannot say whether
    the customer is one of them — the audit reports `product_seller_unknown` and the score is `null`,
    which is honest rather than a claim that they are missing from Google Shopping.

    Nothing infers a seller name from the customer's domain. Measured against a live Google Shopping
    response: every listing carries a `seller` name and a **null** `domain`, so a near-match on a
    trading name is the only thing a guess could use — and a wrong one would report a stranger's price
    as the customer's own, on a screen they pay for, with nothing downstream able to detect it.

    Sending more products than the plan allows is refused with `422` naming the allowance. It is **not**
    truncated: silently auditing the first ten of two hundred reads as a complete list on the very
    screen the customer checks.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityProductsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityProductsBody,
) -> Response[Error | VisibilityTarget]:
    """Set the products to price-track, and the seller names to look for.

     The products and the merchant names are set together because they are only useful together. With
    products and no seller name we can read the shelf and list who is on it, but we cannot say whether
    the customer is one of them — the audit reports `product_seller_unknown` and the score is `null`,
    which is honest rather than a claim that they are missing from Google Shopping.

    Nothing infers a seller name from the customer's domain. Measured against a live Google Shopping
    response: every listing carries a `seller` name and a **null** `domain`, so a near-match on a
    trading name is the only thing a guess could use — and a wrong one would report a stranger's price
    as the customer's own, on a screen they pay for, with nothing downstream able to detect it.

    Sending more products than the plan allows is refused with `422` naming the allowance. It is **not**
    truncated: silently auditing the first ten of two hundred reads as a complete list on the very
    screen the customer checks.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityProductsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SetVisibilityProductsBody,
) -> Error | VisibilityTarget | None:
    """Set the products to price-track, and the seller names to look for.

     The products and the merchant names are set together because they are only useful together. With
    products and no seller name we can read the shelf and list who is on it, but we cannot say whether
    the customer is one of them — the audit reports `product_seller_unknown` and the score is `null`,
    which is honest rather than a claim that they are missing from Google Shopping.

    Nothing infers a seller name from the customer's domain. Measured against a live Google Shopping
    response: every listing carries a `seller` name and a **null** `domain`, so a near-match on a
    trading name is the only thing a guess could use — and a wrong one would report a stranger's price
    as the customer's own, on a screen they pay for, with nothing downstream able to detect it.

    Sending more products than the plan allows is refused with `422` naming the allowance. It is **not**
    truncated: silently auditing the first ten of two hundred reads as a complete list on the very
    screen the customer checks.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityProductsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            body=body,
        )
    ).parsed
