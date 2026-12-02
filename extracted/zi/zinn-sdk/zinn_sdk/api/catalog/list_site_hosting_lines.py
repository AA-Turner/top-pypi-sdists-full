from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_hosting_line_list import SiteHostingLineList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/app/site-hosting-lines",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteHostingLineList | None:
    if response.status_code == 200:
        response_200 = SiteHostingLineList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteHostingLineList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteHostingLineList]:
    """List the product lines a SITE can be created on.

     The subset of `listInAppProductLines` a website can actually live on, and the catalogue half of what
    a deploy or migrate picker needs.

    ⚖️ **Owner, 2026-09-09, on the migration flow:** *"When it allows them to select a hosting type to
    migrate to, does it only show them the hosting types they actually own and say for other hosting
    plans they need to buy it first type of thing?"*. Measured live the same day, the migration screen
    offered **eighteen** lines — of which **four sell something that is not a website**: Zinn® Boards,
    Zinn® Managed Databases, Zinn® Vector Databases and email for an external domain. A managed database
    has no document root; Boards is a project board.

    ⛔ **The predicate is derived, never enumerated.** A line appears here iff some purchasable plan on
    it grants a positive or unlimited `max_sites` — which is exactly the entitlement a site create
    spends, so this cannot drift from what `POST /v1/sites` accepts. A hand-written deny list would be
    right on the day it was typed and would silently offer the fifth non-hosting line an operator seeds
    tomorrow.

    ⛔ **It says nothing about whether the caller can afford one.** *"Do I already have room"* is
    `getDeployablePlans`, and the two stay apart: a screen composes them — the owned half to offer, the
    difference to upsell. Reseller clients see only the lines their provider still sells, exactly as
    `listInAppProductLines` does, so nothing here can be bought and then refused by the cart.

    `internal` lines (the staff tariff) are excluded: they grant unlimited sites and are assigned by
    staff, so offering one advertises a plan the customer cannot buy.

    Requires authentication and nothing else. `Cache-Control: private, no-store` — the list carries in-
    app-only lines, so a shared cache would hand them to the next anonymous visitor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteHostingLineList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteHostingLineList | None:
    """List the product lines a SITE can be created on.

     The subset of `listInAppProductLines` a website can actually live on, and the catalogue half of what
    a deploy or migrate picker needs.

    ⚖️ **Owner, 2026-09-09, on the migration flow:** *"When it allows them to select a hosting type to
    migrate to, does it only show them the hosting types they actually own and say for other hosting
    plans they need to buy it first type of thing?"*. Measured live the same day, the migration screen
    offered **eighteen** lines — of which **four sell something that is not a website**: Zinn® Boards,
    Zinn® Managed Databases, Zinn® Vector Databases and email for an external domain. A managed database
    has no document root; Boards is a project board.

    ⛔ **The predicate is derived, never enumerated.** A line appears here iff some purchasable plan on
    it grants a positive or unlimited `max_sites` — which is exactly the entitlement a site create
    spends, so this cannot drift from what `POST /v1/sites` accepts. A hand-written deny list would be
    right on the day it was typed and would silently offer the fifth non-hosting line an operator seeds
    tomorrow.

    ⛔ **It says nothing about whether the caller can afford one.** *"Do I already have room"* is
    `getDeployablePlans`, and the two stay apart: a screen composes them — the owned half to offer, the
    difference to upsell. Reseller clients see only the lines their provider still sells, exactly as
    `listInAppProductLines` does, so nothing here can be bought and then refused by the cart.

    `internal` lines (the staff tariff) are excluded: they grant unlimited sites and are assigned by
    staff, so offering one advertises a plan the customer cannot buy.

    Requires authentication and nothing else. `Cache-Control: private, no-store` — the list carries in-
    app-only lines, so a shared cache would hand them to the next anonymous visitor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteHostingLineList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteHostingLineList]:
    """List the product lines a SITE can be created on.

     The subset of `listInAppProductLines` a website can actually live on, and the catalogue half of what
    a deploy or migrate picker needs.

    ⚖️ **Owner, 2026-09-09, on the migration flow:** *"When it allows them to select a hosting type to
    migrate to, does it only show them the hosting types they actually own and say for other hosting
    plans they need to buy it first type of thing?"*. Measured live the same day, the migration screen
    offered **eighteen** lines — of which **four sell something that is not a website**: Zinn® Boards,
    Zinn® Managed Databases, Zinn® Vector Databases and email for an external domain. A managed database
    has no document root; Boards is a project board.

    ⛔ **The predicate is derived, never enumerated.** A line appears here iff some purchasable plan on
    it grants a positive or unlimited `max_sites` — which is exactly the entitlement a site create
    spends, so this cannot drift from what `POST /v1/sites` accepts. A hand-written deny list would be
    right on the day it was typed and would silently offer the fifth non-hosting line an operator seeds
    tomorrow.

    ⛔ **It says nothing about whether the caller can afford one.** *"Do I already have room"* is
    `getDeployablePlans`, and the two stay apart: a screen composes them — the owned half to offer, the
    difference to upsell. Reseller clients see only the lines their provider still sells, exactly as
    `listInAppProductLines` does, so nothing here can be bought and then refused by the cart.

    `internal` lines (the staff tariff) are excluded: they grant unlimited sites and are assigned by
    staff, so offering one advertises a plan the customer cannot buy.

    Requires authentication and nothing else. `Cache-Control: private, no-store` — the list carries in-
    app-only lines, so a shared cache would hand them to the next anonymous visitor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteHostingLineList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteHostingLineList | None:
    """List the product lines a SITE can be created on.

     The subset of `listInAppProductLines` a website can actually live on, and the catalogue half of what
    a deploy or migrate picker needs.

    ⚖️ **Owner, 2026-09-09, on the migration flow:** *"When it allows them to select a hosting type to
    migrate to, does it only show them the hosting types they actually own and say for other hosting
    plans they need to buy it first type of thing?"*. Measured live the same day, the migration screen
    offered **eighteen** lines — of which **four sell something that is not a website**: Zinn® Boards,
    Zinn® Managed Databases, Zinn® Vector Databases and email for an external domain. A managed database
    has no document root; Boards is a project board.

    ⛔ **The predicate is derived, never enumerated.** A line appears here iff some purchasable plan on
    it grants a positive or unlimited `max_sites` — which is exactly the entitlement a site create
    spends, so this cannot drift from what `POST /v1/sites` accepts. A hand-written deny list would be
    right on the day it was typed and would silently offer the fifth non-hosting line an operator seeds
    tomorrow.

    ⛔ **It says nothing about whether the caller can afford one.** *"Do I already have room"* is
    `getDeployablePlans`, and the two stay apart: a screen composes them — the owned half to offer, the
    difference to upsell. Reseller clients see only the lines their provider still sells, exactly as
    `listInAppProductLines` does, so nothing here can be bought and then refused by the cart.

    `internal` lines (the staff tariff) are excluded: they grant unlimited sites and are assigned by
    staff, so offering one advertises a plan the customer cannot buy.

    Requires authentication and nothing else. `Cache-Control: private, no-store` — the list carries in-
    app-only lines, so a shared cache would hand them to the next anonymous visitor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteHostingLineList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
