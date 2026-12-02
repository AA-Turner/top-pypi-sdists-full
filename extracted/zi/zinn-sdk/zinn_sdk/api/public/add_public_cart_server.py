from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_cart import PublicCart
from ...models.public_cart_server_create import PublicCartServerCreate
from ...types import Response


def _get_kwargs(
    token: str,
    *,
    body: PublicCartServerCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/cart/{token}/server".format(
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
    body: PublicCartServerCreate,
) -> Response[Error | PublicCart]:
    """Add one cloud machine to an anonymous cart.

     The anonymous half of `POST /v1/carts/{cartId}/lines` with `kind=compute_server` (#1741). Before it
    existed a machine could not be bought without an account at all, so `/hosting/cloud` — ten
    published, priced Zinn® Cloud tiers — sent every visitor to `/auth/register` first.

    The price is computed by the server from the catalogue in the cart's own currency; anything sent by
    the client is ignored. Everything answerable **without an org** is answered now: the size is one we
    sell, it is a compute size, it has a vendor spec token, the cadence has a price, the machine's name
    is free within this basket. A refusal here is a `422` the visitor can act on while they are still
    looking at the configurator.

    ⛔ A machine on an account we hold (every size on sale today) or one priced per data centre answers
    `422` here: its data centre, operating system and SSH key cannot be carried by this basket, so the
    public site sends the visitor to register and on to the signed-in builder. The basket logic stands
    for a resold size only.

    Everything that **needs** an org — the provider, the data centre and the vendor account's funding —
    is validated at `createPublicCheckout` instead, which is the first instant an org exists and is
    still **before any card is taken**. So a vendor refusal arrives as a sentence, never as a charge
    with no machine behind it.

    There is deliberately no `zone`, `provider`, `disk` or `bandwidth` field: each is answered by an
    org-scoped live vendor read the anonymous funnel cannot make, and a guessed value is one only the
    vendor would disagree with, after the charge.

    Args:
        token (str):
        body (PublicCartServerCreate):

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
    body: PublicCartServerCreate,
) -> Error | PublicCart | None:
    """Add one cloud machine to an anonymous cart.

     The anonymous half of `POST /v1/carts/{cartId}/lines` with `kind=compute_server` (#1741). Before it
    existed a machine could not be bought without an account at all, so `/hosting/cloud` — ten
    published, priced Zinn® Cloud tiers — sent every visitor to `/auth/register` first.

    The price is computed by the server from the catalogue in the cart's own currency; anything sent by
    the client is ignored. Everything answerable **without an org** is answered now: the size is one we
    sell, it is a compute size, it has a vendor spec token, the cadence has a price, the machine's name
    is free within this basket. A refusal here is a `422` the visitor can act on while they are still
    looking at the configurator.

    ⛔ A machine on an account we hold (every size on sale today) or one priced per data centre answers
    `422` here: its data centre, operating system and SSH key cannot be carried by this basket, so the
    public site sends the visitor to register and on to the signed-in builder. The basket logic stands
    for a resold size only.

    Everything that **needs** an org — the provider, the data centre and the vendor account's funding —
    is validated at `createPublicCheckout` instead, which is the first instant an org exists and is
    still **before any card is taken**. So a vendor refusal arrives as a sentence, never as a charge
    with no machine behind it.

    There is deliberately no `zone`, `provider`, `disk` or `bandwidth` field: each is answered by an
    org-scoped live vendor read the anonymous funnel cannot make, and a guessed value is one only the
    vendor would disagree with, after the charge.

    Args:
        token (str):
        body (PublicCartServerCreate):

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
    body: PublicCartServerCreate,
) -> Response[Error | PublicCart]:
    """Add one cloud machine to an anonymous cart.

     The anonymous half of `POST /v1/carts/{cartId}/lines` with `kind=compute_server` (#1741). Before it
    existed a machine could not be bought without an account at all, so `/hosting/cloud` — ten
    published, priced Zinn® Cloud tiers — sent every visitor to `/auth/register` first.

    The price is computed by the server from the catalogue in the cart's own currency; anything sent by
    the client is ignored. Everything answerable **without an org** is answered now: the size is one we
    sell, it is a compute size, it has a vendor spec token, the cadence has a price, the machine's name
    is free within this basket. A refusal here is a `422` the visitor can act on while they are still
    looking at the configurator.

    ⛔ A machine on an account we hold (every size on sale today) or one priced per data centre answers
    `422` here: its data centre, operating system and SSH key cannot be carried by this basket, so the
    public site sends the visitor to register and on to the signed-in builder. The basket logic stands
    for a resold size only.

    Everything that **needs** an org — the provider, the data centre and the vendor account's funding —
    is validated at `createPublicCheckout` instead, which is the first instant an org exists and is
    still **before any card is taken**. So a vendor refusal arrives as a sentence, never as a charge
    with no machine behind it.

    There is deliberately no `zone`, `provider`, `disk` or `bandwidth` field: each is answered by an
    org-scoped live vendor read the anonymous funnel cannot make, and a guessed value is one only the
    vendor would disagree with, after the charge.

    Args:
        token (str):
        body (PublicCartServerCreate):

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
    body: PublicCartServerCreate,
) -> Error | PublicCart | None:
    """Add one cloud machine to an anonymous cart.

     The anonymous half of `POST /v1/carts/{cartId}/lines` with `kind=compute_server` (#1741). Before it
    existed a machine could not be bought without an account at all, so `/hosting/cloud` — ten
    published, priced Zinn® Cloud tiers — sent every visitor to `/auth/register` first.

    The price is computed by the server from the catalogue in the cart's own currency; anything sent by
    the client is ignored. Everything answerable **without an org** is answered now: the size is one we
    sell, it is a compute size, it has a vendor spec token, the cadence has a price, the machine's name
    is free within this basket. A refusal here is a `422` the visitor can act on while they are still
    looking at the configurator.

    ⛔ A machine on an account we hold (every size on sale today) or one priced per data centre answers
    `422` here: its data centre, operating system and SSH key cannot be carried by this basket, so the
    public site sends the visitor to register and on to the signed-in builder. The basket logic stands
    for a resold size only.

    Everything that **needs** an org — the provider, the data centre and the vendor account's funding —
    is validated at `createPublicCheckout` instead, which is the first instant an org exists and is
    still **before any card is taken**. So a vendor refusal arrives as a sentence, never as a charge
    with no machine behind it.

    There is deliberately no `zone`, `provider`, `disk` or `bandwidth` field: each is answered by an
    org-scoped live vendor read the anonymous funnel cannot make, and a guessed value is one only the
    vendor would disagree with, after the charge.

    Args:
        token (str):
        body (PublicCartServerCreate):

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
