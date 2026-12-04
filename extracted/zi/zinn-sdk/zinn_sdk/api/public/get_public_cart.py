from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_cart import PublicCart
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
        "url": "/v1/public/cart/{token}".format(
            token=quote(str(token), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PublicCart | None:
    if response.status_code == 200:
        response_200 = PublicCart.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PublicCart]:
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
) -> Response[Error | PublicCart]:
    """Get an anonymous cart.

     Returns the cart with every item re-priced from the live catalog and its pre-tax totals. Tax is not
    computed here — it depends on the billing country, which a guest cart does not have until checkout.
    A token that is unknown, malformed, expired or already checked out all return the same `404`.

    Args:
        token (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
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
) -> Error | PublicCart | None:
    """Get an anonymous cart.

     Returns the cart with every item re-priced from the live catalog and its pre-tax totals. Tax is not
    computed here — it depends on the billing country, which a guest cart does not have until checkout.
    A token that is unknown, malformed, expired or already checked out all return the same `404`.

    Args:
        token (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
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
) -> Response[Error | PublicCart]:
    """Get an anonymous cart.

     Returns the cart with every item re-priced from the live catalog and its pre-tax totals. Tax is not
    computed here — it depends on the billing country, which a guest cart does not have until checkout.
    A token that is unknown, malformed, expired or already checked out all return the same `404`.

    Args:
        token (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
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
) -> Error | PublicCart | None:
    """Get an anonymous cart.

     Returns the cart with every item re-priced from the live catalog and its pre-tax totals. Tax is not
    computed here — it depends on the billing country, which a guest cart does not have until checkout.
    A token that is unknown, malformed, expired or already checked out all return the same `404`.

    Args:
        token (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            locale=locale,
        )
    ).parsed
