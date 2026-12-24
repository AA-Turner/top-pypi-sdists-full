from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_affiliate_banner_design import GetAffiliateBannerDesign
from ...models.get_affiliate_banner_fmt import GetAffiliateBannerFmt
from ...models.get_affiliate_banner_product import GetAffiliateBannerProduct
from ...models.get_affiliate_banner_size import GetAffiliateBannerSize
from ...types import UNSET, Response, Unset


def _get_kwargs(
    ref: str,
    product: GetAffiliateBannerProduct,
    size: GetAffiliateBannerSize,
    fmt: GetAffiliateBannerFmt,
    *,
    design: GetAffiliateBannerDesign | Unset = GetAffiliateBannerDesign.LIGHT,
    locale: str | Unset = "en",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_design: str | Unset = UNSET
    if not isinstance(design, Unset):
        json_design = design.value

    params["design"] = json_design

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/affiliate/banners/{ref}/{product}/{size}.{fmt}".format(
            ref=quote(str(ref), safe=""),
            product=quote(str(product), safe=""),
            size=quote(str(size), safe=""),
            fmt=quote(str(fmt), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | None:
    if response.status_code == 304:
        return None

    if response.status_code == 404:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ref: str,
    product: GetAffiliateBannerProduct,
    size: GetAffiliateBannerSize,
    fmt: GetAffiliateBannerFmt,
    *,
    client: AuthenticatedClient | Client,
    design: GetAffiliateBannerDesign | Unset = GetAffiliateBannerDesign.LIGHT,
    locale: str | Unset = "en",
) -> Response[Any]:
    """An affiliate banner image carrying the affiliate's link (public).

     AF-5-01..04. Rendered per product, size, design and locale; the SVG wraps the banner in a link to
    the product page with `?ref=<code>`. The code is only shape-checked, never looked up, so an unknown
    code renders like a real one. Copy is translated through the platform catalogue and falls back to
    English. Cached a day (`Cache-Control`, `ETag`).

    Args:
        ref (str):
        product (GetAffiliateBannerProduct):
        size (GetAffiliateBannerSize):
        fmt (GetAffiliateBannerFmt):
        design (GetAffiliateBannerDesign | Unset):  Default: GetAffiliateBannerDesign.LIGHT.
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        ref=ref,
        product=product,
        size=size,
        fmt=fmt,
        design=design,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    ref: str,
    product: GetAffiliateBannerProduct,
    size: GetAffiliateBannerSize,
    fmt: GetAffiliateBannerFmt,
    *,
    client: AuthenticatedClient | Client,
    design: GetAffiliateBannerDesign | Unset = GetAffiliateBannerDesign.LIGHT,
    locale: str | Unset = "en",
) -> Response[Any]:
    """An affiliate banner image carrying the affiliate's link (public).

     AF-5-01..04. Rendered per product, size, design and locale; the SVG wraps the banner in a link to
    the product page with `?ref=<code>`. The code is only shape-checked, never looked up, so an unknown
    code renders like a real one. Copy is translated through the platform catalogue and falls back to
    English. Cached a day (`Cache-Control`, `ETag`).

    Args:
        ref (str):
        product (GetAffiliateBannerProduct):
        size (GetAffiliateBannerSize):
        fmt (GetAffiliateBannerFmt):
        design (GetAffiliateBannerDesign | Unset):  Default: GetAffiliateBannerDesign.LIGHT.
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        ref=ref,
        product=product,
        size=size,
        fmt=fmt,
        design=design,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
