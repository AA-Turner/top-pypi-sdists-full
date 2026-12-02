from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_product_code import SeoProductCode
from ...models.seo_product_input import SeoProductInput
from ...models.seo_product_run import SeoProductRun
from ...types import Response


def _get_kwargs(
    product: SeoProductCode,
    *,
    body: SeoProductInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/products/{product}/runs".format(
            product=quote(str(product), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoProductRun | None:
    if response.status_code == 202:
        response_202 = SeoProductRun.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoProductRun]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    product: SeoProductCode,
    *,
    client: AuthenticatedClient,
    body: SeoProductInput,
) -> Response[Error | SeoProductRun]:
    """Run one credit tool now. Spends credits.

     Needs the `seo.spend` scope. Every unit is debited up front (units x the unit price, under the
    site's own spend so its monthly limit counts it) and the run happens in the background: read it with
    `getSeoProductRun`. Every unit the data supplier did not answer is refunded — the site pays only for
    answers. A run that could not be started is refunded in full before the answer (`503`).

    Refused before anything is spent: unusable parameters (`422`, a refusal naming the field), not
    enough credit, the site's monthly limit or an account not in good standing (`403`).

    Args:
        product (SeoProductCode): `geo_grid` local rank grid (zs-520) · `reviews`
            Google/Trustpilot/Tripadvisor reviews (zs-521) · `shopping` Google Shopping price and
            position (zs-522) · `traffic` competitor traffic and top pages (zs-523) · `snapshot`
            results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology
            lookup (zs-528) · `questions` "People also ask" (zs-529) · `brief` content brief from the
            top ten (zs-530) · `domain_overview` any domain's traffic, keywords, top pages and
            backlink summary (zs-653, billed in `domain_report`) · `visibility` share of search
            visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        body (SeoProductInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductRun]
    """

    kwargs = _get_kwargs(
        product=product,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    product: SeoProductCode,
    *,
    client: AuthenticatedClient,
    body: SeoProductInput,
) -> Error | SeoProductRun | None:
    """Run one credit tool now. Spends credits.

     Needs the `seo.spend` scope. Every unit is debited up front (units x the unit price, under the
    site's own spend so its monthly limit counts it) and the run happens in the background: read it with
    `getSeoProductRun`. Every unit the data supplier did not answer is refunded — the site pays only for
    answers. A run that could not be started is refunded in full before the answer (`503`).

    Refused before anything is spent: unusable parameters (`422`, a refusal naming the field), not
    enough credit, the site's monthly limit or an account not in good standing (`403`).

    Args:
        product (SeoProductCode): `geo_grid` local rank grid (zs-520) · `reviews`
            Google/Trustpilot/Tripadvisor reviews (zs-521) · `shopping` Google Shopping price and
            position (zs-522) · `traffic` competitor traffic and top pages (zs-523) · `snapshot`
            results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology
            lookup (zs-528) · `questions` "People also ask" (zs-529) · `brief` content brief from the
            top ten (zs-530) · `domain_overview` any domain's traffic, keywords, top pages and
            backlink summary (zs-653, billed in `domain_report`) · `visibility` share of search
            visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        body (SeoProductInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductRun
    """

    return sync_detailed(
        product=product,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    product: SeoProductCode,
    *,
    client: AuthenticatedClient,
    body: SeoProductInput,
) -> Response[Error | SeoProductRun]:
    """Run one credit tool now. Spends credits.

     Needs the `seo.spend` scope. Every unit is debited up front (units x the unit price, under the
    site's own spend so its monthly limit counts it) and the run happens in the background: read it with
    `getSeoProductRun`. Every unit the data supplier did not answer is refunded — the site pays only for
    answers. A run that could not be started is refunded in full before the answer (`503`).

    Refused before anything is spent: unusable parameters (`422`, a refusal naming the field), not
    enough credit, the site's monthly limit or an account not in good standing (`403`).

    Args:
        product (SeoProductCode): `geo_grid` local rank grid (zs-520) · `reviews`
            Google/Trustpilot/Tripadvisor reviews (zs-521) · `shopping` Google Shopping price and
            position (zs-522) · `traffic` competitor traffic and top pages (zs-523) · `snapshot`
            results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology
            lookup (zs-528) · `questions` "People also ask" (zs-529) · `brief` content brief from the
            top ten (zs-530) · `domain_overview` any domain's traffic, keywords, top pages and
            backlink summary (zs-653, billed in `domain_report`) · `visibility` share of search
            visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        body (SeoProductInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductRun]
    """

    kwargs = _get_kwargs(
        product=product,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    product: SeoProductCode,
    *,
    client: AuthenticatedClient,
    body: SeoProductInput,
) -> Error | SeoProductRun | None:
    """Run one credit tool now. Spends credits.

     Needs the `seo.spend` scope. Every unit is debited up front (units x the unit price, under the
    site's own spend so its monthly limit counts it) and the run happens in the background: read it with
    `getSeoProductRun`. Every unit the data supplier did not answer is refunded — the site pays only for
    answers. A run that could not be started is refunded in full before the answer (`503`).

    Refused before anything is spent: unusable parameters (`422`, a refusal naming the field), not
    enough credit, the site's monthly limit or an account not in good standing (`403`).

    Args:
        product (SeoProductCode): `geo_grid` local rank grid (zs-520) · `reviews`
            Google/Trustpilot/Tripadvisor reviews (zs-521) · `shopping` Google Shopping price and
            position (zs-522) · `traffic` competitor traffic and top pages (zs-523) · `snapshot`
            results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology
            lookup (zs-528) · `questions` "People also ask" (zs-529) · `brief` content brief from the
            top ten (zs-530) · `domain_overview` any domain's traffic, keywords, top pages and
            backlink summary (zs-653, billed in `domain_report`) · `visibility` share of search
            visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        body (SeoProductInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductRun
    """

    return (
        await asyncio_detailed(
            product=product,
            client=client,
            body=body,
        )
    ).parsed
