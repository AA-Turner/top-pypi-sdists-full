from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_hosting_regions_include import ListHostingRegionsInclude
from ...models.list_hosting_regions_response_200 import ListHostingRegionsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
    include: ListHostingRegionsInclude | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    json_include: str | Unset = UNSET
    if not isinstance(include, Unset):
        json_include = include.value

    params["include"] = json_include

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/app/regions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListHostingRegionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListHostingRegionsResponse200.from_dict(response.json())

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
) -> Response[Error | ListHostingRegionsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    include: ListHostingRegionsInclude | Unset = UNSET,
) -> Response[Error | ListHostingRegionsResponse200]:
    """List the hosting regions a new site can be placed in right now.

     The regions of our own fleet that have a box able to take a new site **right now** — derived from
    the servers registered in each region, never from a typed list. A region with no capacity is simply
    absent: there is no "coming soon" entry to render. When a server is registered in a new region it
    appears here on the next read, with no client change.

    `code` is the value `createSite`, the checkout (`addCartLine`) and `createPartnerHostingOrder`
    accept as `region`. Sending a region that is not in this list is refused **before** anything is
    created: a region we run that has no capacity today is a `422` with error code `REGION_UNAVAILABLE`
    (`region_unavailable` on the partner order), naming the regions that are available.

    Render `name_key` from your catalogue where you have one (our own consoles carry it in every
    language); `city` is the English fallback and `country` is ISO-3166 alpha-2 for a decorative flag —
    never the accessible name. With exactly one region a client may state it as a fact rather than
    render a one-option picker.

    Signed-in, non-tenant data (a partner API key reaches it exactly as it reaches
    `listInAppCatalogPlans`). `product_line` narrows the answer to boxes that serve that line in the
    pool its sites are placed in; a line placed on no box of ours (cloud, compute, mail, agents…) or an
    unknown code answers an empty list. `include=unavailable` adds every region we run with `available:
    false` — for staff tooling only; a picker must never pass it.

    Args:
        product_line (str | Unset):
        include (ListHostingRegionsInclude | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListHostingRegionsResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        include=include,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    include: ListHostingRegionsInclude | Unset = UNSET,
) -> Error | ListHostingRegionsResponse200 | None:
    """List the hosting regions a new site can be placed in right now.

     The regions of our own fleet that have a box able to take a new site **right now** — derived from
    the servers registered in each region, never from a typed list. A region with no capacity is simply
    absent: there is no "coming soon" entry to render. When a server is registered in a new region it
    appears here on the next read, with no client change.

    `code` is the value `createSite`, the checkout (`addCartLine`) and `createPartnerHostingOrder`
    accept as `region`. Sending a region that is not in this list is refused **before** anything is
    created: a region we run that has no capacity today is a `422` with error code `REGION_UNAVAILABLE`
    (`region_unavailable` on the partner order), naming the regions that are available.

    Render `name_key` from your catalogue where you have one (our own consoles carry it in every
    language); `city` is the English fallback and `country` is ISO-3166 alpha-2 for a decorative flag —
    never the accessible name. With exactly one region a client may state it as a fact rather than
    render a one-option picker.

    Signed-in, non-tenant data (a partner API key reaches it exactly as it reaches
    `listInAppCatalogPlans`). `product_line` narrows the answer to boxes that serve that line in the
    pool its sites are placed in; a line placed on no box of ours (cloud, compute, mail, agents…) or an
    unknown code answers an empty list. `include=unavailable` adds every region we run with `available:
    false` — for staff tooling only; a picker must never pass it.

    Args:
        product_line (str | Unset):
        include (ListHostingRegionsInclude | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListHostingRegionsResponse200
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
        include=include,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    include: ListHostingRegionsInclude | Unset = UNSET,
) -> Response[Error | ListHostingRegionsResponse200]:
    """List the hosting regions a new site can be placed in right now.

     The regions of our own fleet that have a box able to take a new site **right now** — derived from
    the servers registered in each region, never from a typed list. A region with no capacity is simply
    absent: there is no "coming soon" entry to render. When a server is registered in a new region it
    appears here on the next read, with no client change.

    `code` is the value `createSite`, the checkout (`addCartLine`) and `createPartnerHostingOrder`
    accept as `region`. Sending a region that is not in this list is refused **before** anything is
    created: a region we run that has no capacity today is a `422` with error code `REGION_UNAVAILABLE`
    (`region_unavailable` on the partner order), naming the regions that are available.

    Render `name_key` from your catalogue where you have one (our own consoles carry it in every
    language); `city` is the English fallback and `country` is ISO-3166 alpha-2 for a decorative flag —
    never the accessible name. With exactly one region a client may state it as a fact rather than
    render a one-option picker.

    Signed-in, non-tenant data (a partner API key reaches it exactly as it reaches
    `listInAppCatalogPlans`). `product_line` narrows the answer to boxes that serve that line in the
    pool its sites are placed in; a line placed on no box of ours (cloud, compute, mail, agents…) or an
    unknown code answers an empty list. `include=unavailable` adds every region we run with `available:
    false` — for staff tooling only; a picker must never pass it.

    Args:
        product_line (str | Unset):
        include (ListHostingRegionsInclude | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListHostingRegionsResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        include=include,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    include: ListHostingRegionsInclude | Unset = UNSET,
) -> Error | ListHostingRegionsResponse200 | None:
    """List the hosting regions a new site can be placed in right now.

     The regions of our own fleet that have a box able to take a new site **right now** — derived from
    the servers registered in each region, never from a typed list. A region with no capacity is simply
    absent: there is no "coming soon" entry to render. When a server is registered in a new region it
    appears here on the next read, with no client change.

    `code` is the value `createSite`, the checkout (`addCartLine`) and `createPartnerHostingOrder`
    accept as `region`. Sending a region that is not in this list is refused **before** anything is
    created: a region we run that has no capacity today is a `422` with error code `REGION_UNAVAILABLE`
    (`region_unavailable` on the partner order), naming the regions that are available.

    Render `name_key` from your catalogue where you have one (our own consoles carry it in every
    language); `city` is the English fallback and `country` is ISO-3166 alpha-2 for a decorative flag —
    never the accessible name. With exactly one region a client may state it as a fact rather than
    render a one-option picker.

    Signed-in, non-tenant data (a partner API key reaches it exactly as it reaches
    `listInAppCatalogPlans`). `product_line` narrows the answer to boxes that serve that line in the
    pool its sites are placed in; a line placed on no box of ours (cloud, compute, mail, agents…) or an
    unknown code answers an empty list. `include=unavailable` adds every region we run with `available:
    false` — for staff tooling only; a picker must never pass it.

    Args:
        product_line (str | Unset):
        include (ListHostingRegionsInclude | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListHostingRegionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
            include=include,
        )
    ).parsed
