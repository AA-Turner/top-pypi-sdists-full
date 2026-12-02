from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.owned_product_line_list import OwnedProductLineList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/product-lines/owned",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OwnedProductLineList | None:
    if response.status_code == 200:
        response_200 = OwnedProductLineList.from_dict(response.json())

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
) -> Response[Error | OwnedProductLineList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OwnedProductLineList]:
    """List the product lines this organization actually has.

     The product lines the caller's organization has, or has ever had, something on — for narrowing a
    list of what they already own, never for choosing what to buy.

    ⚖️ **Owner, 2026-09-08:** *"in the filters it shows all product lines, even when they do not have
    any products in that line or never brought it, it should only show the hosting types they actually
    own or used so to speak."* Measured that morning on a real account with seven sites across **two**
    lines, the sites filter offered **sixteen**; fourteen of them could only narrow the list to nothing.

    A line is returned when the organization has a **site** on it — including `deleted` sites, so the
    deleted-sites screen stays filterable and a line whose sites are all gone stays listed. ⚖️ **Sites
    only since P2-133** (V2 review 2026-11-16, *"list only lines with sites"*): a subscription with no
    site on its line (Zinn® Ads, Boards, AI Hosting, Managed Databases, Cloud Servers) no longer adds
    the line, because the filter narrows sites and that option could only ever narrow the list to
    nothing. The site read follows the selected organization, so a white-label client never sees a line
    (such as `internal`) that only its reseller holds.

    ⛔ **Not the list to offer when somebody is BUYING.** Restricting a purchase flow to lines already
    owned means a customer can never buy their first line. Use `listProductLines` (or
    `listInAppProductLines`) for that.

    ⛔ **Authenticated and tenant-scoped**, unlike the other `/v1/catalog` reads: it is a fact about one
    organization's estate, computed over exactly the scope `listSites` reads (`sites.view`), so the
    filter and the rows it filters cannot disagree. Served `Cache-Control: no-store` — a shared cache in
    front of it would serve one organization's lines to the next caller.

    ⛔ Retired, internal and in-app-only lines are **not** filtered out here, unlike the public
    catalogue. Every code in the response is present because a row of theirs names it, so there is
    nothing to leak — and a retired line whose sites still exist must stay filterable, or those sites
    become unreachable by filter with nothing to tell the customer why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnedProductLineList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | OwnedProductLineList | None:
    """List the product lines this organization actually has.

     The product lines the caller's organization has, or has ever had, something on — for narrowing a
    list of what they already own, never for choosing what to buy.

    ⚖️ **Owner, 2026-09-08:** *"in the filters it shows all product lines, even when they do not have
    any products in that line or never brought it, it should only show the hosting types they actually
    own or used so to speak."* Measured that morning on a real account with seven sites across **two**
    lines, the sites filter offered **sixteen**; fourteen of them could only narrow the list to nothing.

    A line is returned when the organization has a **site** on it — including `deleted` sites, so the
    deleted-sites screen stays filterable and a line whose sites are all gone stays listed. ⚖️ **Sites
    only since P2-133** (V2 review 2026-11-16, *"list only lines with sites"*): a subscription with no
    site on its line (Zinn® Ads, Boards, AI Hosting, Managed Databases, Cloud Servers) no longer adds
    the line, because the filter narrows sites and that option could only ever narrow the list to
    nothing. The site read follows the selected organization, so a white-label client never sees a line
    (such as `internal`) that only its reseller holds.

    ⛔ **Not the list to offer when somebody is BUYING.** Restricting a purchase flow to lines already
    owned means a customer can never buy their first line. Use `listProductLines` (or
    `listInAppProductLines`) for that.

    ⛔ **Authenticated and tenant-scoped**, unlike the other `/v1/catalog` reads: it is a fact about one
    organization's estate, computed over exactly the scope `listSites` reads (`sites.view`), so the
    filter and the rows it filters cannot disagree. Served `Cache-Control: no-store` — a shared cache in
    front of it would serve one organization's lines to the next caller.

    ⛔ Retired, internal and in-app-only lines are **not** filtered out here, unlike the public
    catalogue. Every code in the response is present because a row of theirs names it, so there is
    nothing to leak — and a retired line whose sites still exist must stay filterable, or those sites
    become unreachable by filter with nothing to tell the customer why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnedProductLineList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OwnedProductLineList]:
    """List the product lines this organization actually has.

     The product lines the caller's organization has, or has ever had, something on — for narrowing a
    list of what they already own, never for choosing what to buy.

    ⚖️ **Owner, 2026-09-08:** *"in the filters it shows all product lines, even when they do not have
    any products in that line or never brought it, it should only show the hosting types they actually
    own or used so to speak."* Measured that morning on a real account with seven sites across **two**
    lines, the sites filter offered **sixteen**; fourteen of them could only narrow the list to nothing.

    A line is returned when the organization has a **site** on it — including `deleted` sites, so the
    deleted-sites screen stays filterable and a line whose sites are all gone stays listed. ⚖️ **Sites
    only since P2-133** (V2 review 2026-11-16, *"list only lines with sites"*): a subscription with no
    site on its line (Zinn® Ads, Boards, AI Hosting, Managed Databases, Cloud Servers) no longer adds
    the line, because the filter narrows sites and that option could only ever narrow the list to
    nothing. The site read follows the selected organization, so a white-label client never sees a line
    (such as `internal`) that only its reseller holds.

    ⛔ **Not the list to offer when somebody is BUYING.** Restricting a purchase flow to lines already
    owned means a customer can never buy their first line. Use `listProductLines` (or
    `listInAppProductLines`) for that.

    ⛔ **Authenticated and tenant-scoped**, unlike the other `/v1/catalog` reads: it is a fact about one
    organization's estate, computed over exactly the scope `listSites` reads (`sites.view`), so the
    filter and the rows it filters cannot disagree. Served `Cache-Control: no-store` — a shared cache in
    front of it would serve one organization's lines to the next caller.

    ⛔ Retired, internal and in-app-only lines are **not** filtered out here, unlike the public
    catalogue. Every code in the response is present because a row of theirs names it, so there is
    nothing to leak — and a retired line whose sites still exist must stay filterable, or those sites
    become unreachable by filter with nothing to tell the customer why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnedProductLineList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | OwnedProductLineList | None:
    """List the product lines this organization actually has.

     The product lines the caller's organization has, or has ever had, something on — for narrowing a
    list of what they already own, never for choosing what to buy.

    ⚖️ **Owner, 2026-09-08:** *"in the filters it shows all product lines, even when they do not have
    any products in that line or never brought it, it should only show the hosting types they actually
    own or used so to speak."* Measured that morning on a real account with seven sites across **two**
    lines, the sites filter offered **sixteen**; fourteen of them could only narrow the list to nothing.

    A line is returned when the organization has a **site** on it — including `deleted` sites, so the
    deleted-sites screen stays filterable and a line whose sites are all gone stays listed. ⚖️ **Sites
    only since P2-133** (V2 review 2026-11-16, *"list only lines with sites"*): a subscription with no
    site on its line (Zinn® Ads, Boards, AI Hosting, Managed Databases, Cloud Servers) no longer adds
    the line, because the filter narrows sites and that option could only ever narrow the list to
    nothing. The site read follows the selected organization, so a white-label client never sees a line
    (such as `internal`) that only its reseller holds.

    ⛔ **Not the list to offer when somebody is BUYING.** Restricting a purchase flow to lines already
    owned means a customer can never buy their first line. Use `listProductLines` (or
    `listInAppProductLines`) for that.

    ⛔ **Authenticated and tenant-scoped**, unlike the other `/v1/catalog` reads: it is a fact about one
    organization's estate, computed over exactly the scope `listSites` reads (`sites.view`), so the
    filter and the rows it filters cannot disagree. Served `Cache-Control: no-store` — a shared cache in
    front of it would serve one organization's lines to the next caller.

    ⛔ Retired, internal and in-app-only lines are **not** filtered out here, unlike the public
    catalogue. Every code in the response is present because a row of theirs names it, so there is
    nothing to leak — and a retired line whose sites still exist must stay filterable, or those sites
    become unreachable by filter with nothing to tell the customer why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnedProductLineList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
