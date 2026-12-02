from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_product_code import SeoProductCode
from ...models.seo_product_run_list import SeoProductRunList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    *,
    product: SeoProductCode | Unset = UNSET,
    limit: int | Unset = 20,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_product: str | Unset = UNSET
    if not isinstance(product, Unset):
        json_product = product.value

    params["product"] = json_product

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/seo-tools/runs".format(
            target_id=quote(str(target_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoProductRunList | None:
    if response.status_code == 200:
        response_200 = SeoProductRunList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoProductRunList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    product: SeoProductCode | Unset = UNSET,
    limit: int | Unset = 20,
) -> Response[Error | SeoProductRunList]:
    """This domain's recent credit-tool runs, from the dashboard and the plugin.

     Up to 50 runs on this domain, newest first, optionally of one tool: the ones started in the
    dashboard and the ones a connected plugin started, each with its answer and money line. Reading
    costs nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product (SeoProductCode | Unset): `geo_grid` local rank grid (zs-520) · `reviews`
            Google/Trustpilot/Tripadvisor reviews (zs-521) · `shopping` Google Shopping price and
            position (zs-522) · `traffic` competitor traffic and top pages (zs-523) · `snapshot`
            results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology
            lookup (zs-528) · `questions` "People also ask" (zs-529) · `brief` content brief from the
            top ten (zs-530) · `domain_overview` any domain's traffic, keywords, top pages and
            backlink summary (zs-653, billed in `domain_report`) · `visibility` share of search
            visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductRunList]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        product=product,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    product: SeoProductCode | Unset = UNSET,
    limit: int | Unset = 20,
) -> Error | SeoProductRunList | None:
    """This domain's recent credit-tool runs, from the dashboard and the plugin.

     Up to 50 runs on this domain, newest first, optionally of one tool: the ones started in the
    dashboard and the ones a connected plugin started, each with its answer and money line. Reading
    costs nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product (SeoProductCode | Unset): `geo_grid` local rank grid (zs-520) · `reviews`
            Google/Trustpilot/Tripadvisor reviews (zs-521) · `shopping` Google Shopping price and
            position (zs-522) · `traffic` competitor traffic and top pages (zs-523) · `snapshot`
            results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology
            lookup (zs-528) · `questions` "People also ask" (zs-529) · `brief` content brief from the
            top ten (zs-530) · `domain_overview` any domain's traffic, keywords, top pages and
            backlink summary (zs-653, billed in `domain_report`) · `visibility` share of search
            visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductRunList
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        product=product,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    product: SeoProductCode | Unset = UNSET,
    limit: int | Unset = 20,
) -> Response[Error | SeoProductRunList]:
    """This domain's recent credit-tool runs, from the dashboard and the plugin.

     Up to 50 runs on this domain, newest first, optionally of one tool: the ones started in the
    dashboard and the ones a connected plugin started, each with its answer and money line. Reading
    costs nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product (SeoProductCode | Unset): `geo_grid` local rank grid (zs-520) · `reviews`
            Google/Trustpilot/Tripadvisor reviews (zs-521) · `shopping` Google Shopping price and
            position (zs-522) · `traffic` competitor traffic and top pages (zs-523) · `snapshot`
            results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology
            lookup (zs-528) · `questions` "People also ask" (zs-529) · `brief` content brief from the
            top ten (zs-530) · `domain_overview` any domain's traffic, keywords, top pages and
            backlink summary (zs-653, billed in `domain_report`) · `visibility` share of search
            visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductRunList]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        product=product,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    product: SeoProductCode | Unset = UNSET,
    limit: int | Unset = 20,
) -> Error | SeoProductRunList | None:
    """This domain's recent credit-tool runs, from the dashboard and the plugin.

     Up to 50 runs on this domain, newest first, optionally of one tool: the ones started in the
    dashboard and the ones a connected plugin started, each with its answer and money line. Reading
    costs nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product (SeoProductCode | Unset): `geo_grid` local rank grid (zs-520) · `reviews`
            Google/Trustpilot/Tripadvisor reviews (zs-521) · `shopping` Google Shopping price and
            position (zs-522) · `traffic` competitor traffic and top pages (zs-523) · `snapshot`
            results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology
            lookup (zs-528) · `questions` "People also ask" (zs-529) · `brief` content brief from the
            top ten (zs-530) · `domain_overview` any domain's traffic, keywords, top pages and
            backlink summary (zs-653, billed in `domain_report`) · `visibility` share of search
            visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        limit (int | Unset):  Default: 20.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductRunList
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            product=product,
            limit=limit,
        )
    ).parsed
