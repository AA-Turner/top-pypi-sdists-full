from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_certificate_products_response_200 import ListCertificateProductsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = "USD",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/certificates/products",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListCertificateProductsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListCertificateProductsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListCertificateProductsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
) -> Response[Error | ListCertificateProductsResponse200]:
    """TLS certificates a customer can buy.

     The Sectigo catalogue, priced per term in the currency asked for.

    ⭐ **Every row carries `free_alternative_exists`, and a client should show it.** Let's Encrypt issues
    domain-validated certificates and wildcards for nothing, and our own Plesk panels already do it — so
    five of the fifteen compete with free. The other ten (organisation-validated, extended-validation,
    code-signing and S/MIME) are impossible with Let's Encrypt. Selling alongside a free option is only
    honest if the screen says which is which.

    ⛔ A product with no price in the requested currency is omitted, never returned at zero: it cannot be
    bought in that currency, and rendering it free is the one error a customer would happily accept.
    Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCertificateProductsResponse200]
    """

    kwargs = _get_kwargs(
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
) -> Error | ListCertificateProductsResponse200 | None:
    """TLS certificates a customer can buy.

     The Sectigo catalogue, priced per term in the currency asked for.

    ⭐ **Every row carries `free_alternative_exists`, and a client should show it.** Let's Encrypt issues
    domain-validated certificates and wildcards for nothing, and our own Plesk panels already do it — so
    five of the fifteen compete with free. The other ten (organisation-validated, extended-validation,
    code-signing and S/MIME) are impossible with Let's Encrypt. Selling alongside a free option is only
    honest if the screen says which is which.

    ⛔ A product with no price in the requested currency is omitted, never returned at zero: it cannot be
    bought in that currency, and rendering it free is the one error a customer would happily accept.
    Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCertificateProductsResponse200
    """

    return sync_detailed(
        client=client,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
) -> Response[Error | ListCertificateProductsResponse200]:
    """TLS certificates a customer can buy.

     The Sectigo catalogue, priced per term in the currency asked for.

    ⭐ **Every row carries `free_alternative_exists`, and a client should show it.** Let's Encrypt issues
    domain-validated certificates and wildcards for nothing, and our own Plesk panels already do it — so
    five of the fifteen compete with free. The other ten (organisation-validated, extended-validation,
    code-signing and S/MIME) are impossible with Let's Encrypt. Selling alongside a free option is only
    honest if the screen says which is which.

    ⛔ A product with no price in the requested currency is omitted, never returned at zero: it cannot be
    bought in that currency, and rendering it free is the one error a customer would happily accept.
    Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCertificateProductsResponse200]
    """

    kwargs = _get_kwargs(
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
) -> Error | ListCertificateProductsResponse200 | None:
    """TLS certificates a customer can buy.

     The Sectigo catalogue, priced per term in the currency asked for.

    ⭐ **Every row carries `free_alternative_exists`, and a client should show it.** Let's Encrypt issues
    domain-validated certificates and wildcards for nothing, and our own Plesk panels already do it — so
    five of the fifteen compete with free. The other ten (organisation-validated, extended-validation,
    code-signing and S/MIME) are impossible with Let's Encrypt. Selling alongside a free option is only
    honest if the screen says which is which.

    ⛔ A product with no price in the requested currency is omitted, never returned at zero: it cannot be
    bought in that currency, and rendering it free is the one error a customer would happily accept.
    Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCertificateProductsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
        )
    ).parsed
