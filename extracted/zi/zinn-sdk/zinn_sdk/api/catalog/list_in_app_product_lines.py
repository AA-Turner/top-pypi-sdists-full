from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.product_line_list import ProductLineList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/app/product-lines",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProductLineList | None:
    if response.status_code == 200:
        response_200 = ProductLineList.from_dict(response.json())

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
) -> Response[Error | ProductLineList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ProductLineList]:
    """List the product lines a signed-in customer may buy, including unadvertised ones.

     Identical to `listProductLines`, plus every line marked **in-app-only** — sold, but never promoted
    on the public site.

    ⚖️ **Owner ruling, 2026-08-16:** email is not a product we sell. It is free with every domain
    registered with us or transferred in. Email for a domain registered *somewhere else* stays
    purchasable *"only form inside the app"* and is not promoted on the frontend, so the `mail` line is
    served here and **not** by `listProductLines`.

    The `seo_services` line is omitted while the staff launch switch `seo_services_sale` ("SEO services
    open for sale") is off for the caller's organisation. It ships off.

    Requires authentication and nothing else — every signed-in customer sees the same catalogue, so
    there is no org to scope to and no permission to require. Responses are `Cache-Control: private, no-
    store`: the body varies by whether the caller is signed in, and a shared cache in front of it would
    hand the in-app catalogue to the next anonymous visitor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProductLineList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ProductLineList | None:
    """List the product lines a signed-in customer may buy, including unadvertised ones.

     Identical to `listProductLines`, plus every line marked **in-app-only** — sold, but never promoted
    on the public site.

    ⚖️ **Owner ruling, 2026-08-16:** email is not a product we sell. It is free with every domain
    registered with us or transferred in. Email for a domain registered *somewhere else* stays
    purchasable *"only form inside the app"* and is not promoted on the frontend, so the `mail` line is
    served here and **not** by `listProductLines`.

    The `seo_services` line is omitted while the staff launch switch `seo_services_sale` ("SEO services
    open for sale") is off for the caller's organisation. It ships off.

    Requires authentication and nothing else — every signed-in customer sees the same catalogue, so
    there is no org to scope to and no permission to require. Responses are `Cache-Control: private, no-
    store`: the body varies by whether the caller is signed in, and a shared cache in front of it would
    hand the in-app catalogue to the next anonymous visitor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProductLineList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ProductLineList]:
    """List the product lines a signed-in customer may buy, including unadvertised ones.

     Identical to `listProductLines`, plus every line marked **in-app-only** — sold, but never promoted
    on the public site.

    ⚖️ **Owner ruling, 2026-08-16:** email is not a product we sell. It is free with every domain
    registered with us or transferred in. Email for a domain registered *somewhere else* stays
    purchasable *"only form inside the app"* and is not promoted on the frontend, so the `mail` line is
    served here and **not** by `listProductLines`.

    The `seo_services` line is omitted while the staff launch switch `seo_services_sale` ("SEO services
    open for sale") is off for the caller's organisation. It ships off.

    Requires authentication and nothing else — every signed-in customer sees the same catalogue, so
    there is no org to scope to and no permission to require. Responses are `Cache-Control: private, no-
    store`: the body varies by whether the caller is signed in, and a shared cache in front of it would
    hand the in-app catalogue to the next anonymous visitor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProductLineList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ProductLineList | None:
    """List the product lines a signed-in customer may buy, including unadvertised ones.

     Identical to `listProductLines`, plus every line marked **in-app-only** — sold, but never promoted
    on the public site.

    ⚖️ **Owner ruling, 2026-08-16:** email is not a product we sell. It is free with every domain
    registered with us or transferred in. Email for a domain registered *somewhere else* stays
    purchasable *"only form inside the app"* and is not promoted on the frontend, so the `mail` line is
    served here and **not** by `listProductLines`.

    The `seo_services` line is omitted while the staff launch switch `seo_services_sale` ("SEO services
    open for sale") is off for the caller's organisation. It ships off.

    Requires authentication and nothing else — every signed-in customer sees the same catalogue, so
    there is no org to scope to and no permission to require. Responses are `Cache-Control: private, no-
    store`: the body varies by whether the caller is signed in, and a shared cache in front of it would
    hand the in-app catalogue to the next anonymous visitor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProductLineList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
