from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.signup_product import SignupProduct
from ...types import Response


def _get_kwargs(
    product: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/signup/products/{product}".format(
            product=quote(str(product), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SignupProduct | None:
    if response.status_code == 200:
        response_200 = SignupProduct.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SignupProduct]:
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
) -> Response[Error | SignupProduct]:
    """The product a product-site sign-up is for, and its free tier.

     P5-147. The product sites link `/signup?product=<slug>`; the sign-up card names the product and,
    where it has a counted free tier, says how much is free. `free_quota` is read from the constant the
    entitlement code enforces (Zinn® Uptime: the free monitors), never typed into the dashboard. Every
    slug answers `200`; an unknown or quota-less product has `free_quota: null`. No database read;
    cacheable for five minutes.

    Args:
        product (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SignupProduct]
    """

    kwargs = _get_kwargs(
        product=product,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    product: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SignupProduct | None:
    """The product a product-site sign-up is for, and its free tier.

     P5-147. The product sites link `/signup?product=<slug>`; the sign-up card names the product and,
    where it has a counted free tier, says how much is free. `free_quota` is read from the constant the
    entitlement code enforces (Zinn® Uptime: the free monitors), never typed into the dashboard. Every
    slug answers `200`; an unknown or quota-less product has `free_quota: null`. No database read;
    cacheable for five minutes.

    Args:
        product (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SignupProduct
    """

    return sync_detailed(
        product=product,
        client=client,
    ).parsed


async def asyncio_detailed(
    product: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SignupProduct]:
    """The product a product-site sign-up is for, and its free tier.

     P5-147. The product sites link `/signup?product=<slug>`; the sign-up card names the product and,
    where it has a counted free tier, says how much is free. `free_quota` is read from the constant the
    entitlement code enforces (Zinn® Uptime: the free monitors), never typed into the dashboard. Every
    slug answers `200`; an unknown or quota-less product has `free_quota: null`. No database read;
    cacheable for five minutes.

    Args:
        product (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SignupProduct]
    """

    kwargs = _get_kwargs(
        product=product,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    product: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SignupProduct | None:
    """The product a product-site sign-up is for, and its free tier.

     P5-147. The product sites link `/signup?product=<slug>`; the sign-up card names the product and,
    where it has a counted free tier, says how much is free. `free_quota` is read from the constant the
    entitlement code enforces (Zinn® Uptime: the free monitors), never typed into the dashboard. Every
    slug answers `200`; an unknown or quota-less product has `free_quota: null`. No database read;
    cacheable for five minutes.

    Args:
        product (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SignupProduct
    """

    return (
        await asyncio_detailed(
            product=product,
            client=client,
        )
    ).parsed
