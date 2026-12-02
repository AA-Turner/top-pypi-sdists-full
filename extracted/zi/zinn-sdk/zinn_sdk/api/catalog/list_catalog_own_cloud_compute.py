from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_catalog_own_cloud_compute_response_200 import ListCatalogOwnCloudComputeResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    include_sold_out: bool | Unset = False,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    params["include_sold_out"] = include_sold_out

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/compute/own-cloud",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | ListCatalogOwnCloudComputeResponse200 | None:
    if response.status_code == 200:
        response_200 = ListCatalogOwnCloudComputeResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | ListCatalogOwnCloudComputeResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_sold_out: bool | Unset = False,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | ListCatalogOwnCloudComputeResponse200]:
    """List the Zinn® Private Cloud sizes, with a "from" price and the cities they run in.

     The **Zinn® Private Cloud** range — the machines we source ourselves rather than resell — for the
    public product page. **Public**, cacheable exactly like `listCatalogCompute` (strong `ETag` + `max-
    age=60`).

    ⛔ **A sibling of `listCatalogCompute`, not a widening of it, and the reason is the price.** Every
    size on this range is priced **per data centre** — the same machine is $33.99 in one city and $44.99
    in another — so `listCatalogCompute`, which by contract returns no data centres, has no honest
    figure to publish for one. This endpoint returns the cities, and every `amount_minor` here is the
    **cheapest** figure across them: a **"from" price**, which is the only kind that exists on a zoned
    range, and which the page must render with the word *from*.

    ⛔ **Nothing here is an offer.** An organisation passes a one-off verification before its first
    machine on this range (owner ruling 2026-08-14), so this read describes a product rather than
    opening a purchase — unlike `listCatalogCompute`, whose whole purpose is feeding an anonymous
    basket. A price is not an offer on this range in a second sense too: a city can be out of stock, and
    buildability is settled live at order time against the provider, never from this list.

    ⛔ `locations` are **our** city slugs (`falkenstein`, `singapore`), never a supplier zone token. The
    words a visitor reads are a translated catalogue entry per locale (§2.19); a zone whose city we have
    no public words for is **omitted**, because a vendor inventory key on an indexed page in 58
    languages is a footprint disclosure nobody asked for (#1956).

    Args:
        include_sold_out (bool | Unset):  Default: False.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ListCatalogOwnCloudComputeResponse200]
    """

    kwargs = _get_kwargs(
        include_sold_out=include_sold_out,
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    include_sold_out: bool | Unset = False,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | ListCatalogOwnCloudComputeResponse200 | None:
    """List the Zinn® Private Cloud sizes, with a "from" price and the cities they run in.

     The **Zinn® Private Cloud** range — the machines we source ourselves rather than resell — for the
    public product page. **Public**, cacheable exactly like `listCatalogCompute` (strong `ETag` + `max-
    age=60`).

    ⛔ **A sibling of `listCatalogCompute`, not a widening of it, and the reason is the price.** Every
    size on this range is priced **per data centre** — the same machine is $33.99 in one city and $44.99
    in another — so `listCatalogCompute`, which by contract returns no data centres, has no honest
    figure to publish for one. This endpoint returns the cities, and every `amount_minor` here is the
    **cheapest** figure across them: a **"from" price**, which is the only kind that exists on a zoned
    range, and which the page must render with the word *from*.

    ⛔ **Nothing here is an offer.** An organisation passes a one-off verification before its first
    machine on this range (owner ruling 2026-08-14), so this read describes a product rather than
    opening a purchase — unlike `listCatalogCompute`, whose whole purpose is feeding an anonymous
    basket. A price is not an offer on this range in a second sense too: a city can be out of stock, and
    buildability is settled live at order time against the provider, never from this list.

    ⛔ `locations` are **our** city slugs (`falkenstein`, `singapore`), never a supplier zone token. The
    words a visitor reads are a translated catalogue entry per locale (§2.19); a zone whose city we have
    no public words for is **omitted**, because a vendor inventory key on an indexed page in 58
    languages is a footprint disclosure nobody asked for (#1956).

    Args:
        include_sold_out (bool | Unset):  Default: False.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ListCatalogOwnCloudComputeResponse200
    """

    return sync_detailed(
        client=client,
        include_sold_out=include_sold_out,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_sold_out: bool | Unset = False,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | ListCatalogOwnCloudComputeResponse200]:
    """List the Zinn® Private Cloud sizes, with a "from" price and the cities they run in.

     The **Zinn® Private Cloud** range — the machines we source ourselves rather than resell — for the
    public product page. **Public**, cacheable exactly like `listCatalogCompute` (strong `ETag` + `max-
    age=60`).

    ⛔ **A sibling of `listCatalogCompute`, not a widening of it, and the reason is the price.** Every
    size on this range is priced **per data centre** — the same machine is $33.99 in one city and $44.99
    in another — so `listCatalogCompute`, which by contract returns no data centres, has no honest
    figure to publish for one. This endpoint returns the cities, and every `amount_minor` here is the
    **cheapest** figure across them: a **"from" price**, which is the only kind that exists on a zoned
    range, and which the page must render with the word *from*.

    ⛔ **Nothing here is an offer.** An organisation passes a one-off verification before its first
    machine on this range (owner ruling 2026-08-14), so this read describes a product rather than
    opening a purchase — unlike `listCatalogCompute`, whose whole purpose is feeding an anonymous
    basket. A price is not an offer on this range in a second sense too: a city can be out of stock, and
    buildability is settled live at order time against the provider, never from this list.

    ⛔ `locations` are **our** city slugs (`falkenstein`, `singapore`), never a supplier zone token. The
    words a visitor reads are a translated catalogue entry per locale (§2.19); a zone whose city we have
    no public words for is **omitted**, because a vendor inventory key on an indexed page in 58
    languages is a footprint disclosure nobody asked for (#1956).

    Args:
        include_sold_out (bool | Unset):  Default: False.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ListCatalogOwnCloudComputeResponse200]
    """

    kwargs = _get_kwargs(
        include_sold_out=include_sold_out,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    include_sold_out: bool | Unset = False,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | ListCatalogOwnCloudComputeResponse200 | None:
    """List the Zinn® Private Cloud sizes, with a "from" price and the cities they run in.

     The **Zinn® Private Cloud** range — the machines we source ourselves rather than resell — for the
    public product page. **Public**, cacheable exactly like `listCatalogCompute` (strong `ETag` + `max-
    age=60`).

    ⛔ **A sibling of `listCatalogCompute`, not a widening of it, and the reason is the price.** Every
    size on this range is priced **per data centre** — the same machine is $33.99 in one city and $44.99
    in another — so `listCatalogCompute`, which by contract returns no data centres, has no honest
    figure to publish for one. This endpoint returns the cities, and every `amount_minor` here is the
    **cheapest** figure across them: a **"from" price**, which is the only kind that exists on a zoned
    range, and which the page must render with the word *from*.

    ⛔ **Nothing here is an offer.** An organisation passes a one-off verification before its first
    machine on this range (owner ruling 2026-08-14), so this read describes a product rather than
    opening a purchase — unlike `listCatalogCompute`, whose whole purpose is feeding an anonymous
    basket. A price is not an offer on this range in a second sense too: a city can be out of stock, and
    buildability is settled live at order time against the provider, never from this list.

    ⛔ `locations` are **our** city slugs (`falkenstein`, `singapore`), never a supplier zone token. The
    words a visitor reads are a translated catalogue entry per locale (§2.19); a zone whose city we have
    no public words for is **omitted**, because a vendor inventory key on an indexed page in 58
    languages is a footprint disclosure nobody asked for (#1956).

    Args:
        include_sold_out (bool | Unset):  Default: False.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ListCatalogOwnCloudComputeResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            include_sold_out=include_sold_out,
            if_none_match=if_none_match,
        )
    ).parsed
