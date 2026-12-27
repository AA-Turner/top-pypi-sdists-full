from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_cart import PublicCart
from ...models.public_cart_item_create import PublicCartItemCreate
from ...types import Response


def _get_kwargs(
    token: str,
    *,
    body: PublicCartItemCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/cart/{token}/items".format(
            token=quote(str(token), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PublicCart | None:
    if response.status_code == 201:
        response_201 = PublicCart.from_dict(response.json())

        return response_201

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
    body: PublicCartItemCreate,
) -> Response[Error | PublicCart]:
    """Add a domain to an anonymous cart.

     Adds one `domain_register` item and returns the updated cart. `availability_token` is the `token`
    from a search result for **this exact name** and is required: it is what proves the item came out of
    a real, rate-limited search rather than being invented, so a name that search would not sell cannot
    be added here either. A stale, forged or now-taken name is a `409`. A cart holds at most 20 items,
    and one name may appear only once. The price is computed by the server; anything sent by the client
    is ignored.

    Args:
        token (str):
        body (PublicCartItemCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartItemCreate,
) -> Error | PublicCart | None:
    """Add a domain to an anonymous cart.

     Adds one `domain_register` item and returns the updated cart. `availability_token` is the `token`
    from a search result for **this exact name** and is required: it is what proves the item came out of
    a real, rate-limited search rather than being invented, so a name that search would not sell cannot
    be added here either. A stale, forged or now-taken name is a `409`. A cart holds at most 20 items,
    and one name may appear only once. The price is computed by the server; anything sent by the client
    is ignored.

    Args:
        token (str):
        body (PublicCartItemCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartItemCreate,
) -> Response[Error | PublicCart]:
    """Add a domain to an anonymous cart.

     Adds one `domain_register` item and returns the updated cart. `availability_token` is the `token`
    from a search result for **this exact name** and is required: it is what proves the item came out of
    a real, rate-limited search rather than being invented, so a name that search would not sell cannot
    be added here either. A stale, forged or now-taken name is a `409`. A cart holds at most 20 items,
    and one name may appear only once. The price is computed by the server; anything sent by the client
    is ignored.

    Args:
        token (str):
        body (PublicCartItemCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartItemCreate,
) -> Error | PublicCart | None:
    """Add a domain to an anonymous cart.

     Adds one `domain_register` item and returns the updated cart. `availability_token` is the `token`
    from a search result for **this exact name** and is required: it is what proves the item came out of
    a real, rate-limited search rather than being invented, so a name that search would not sell cannot
    be added here either. A stale, forged or now-taken name is a `409`. A cart holds at most 20 items,
    and one name may appear only once. The price is computed by the server; anything sent by the client
    is ignored.

    Args:
        token (str):
        body (PublicCartItemCreate):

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
            body=body,
        )
    ).parsed
