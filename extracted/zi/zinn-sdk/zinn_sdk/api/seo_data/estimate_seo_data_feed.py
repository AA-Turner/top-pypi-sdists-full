from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.estimate_seo_data_feed_body import EstimateSeoDataFeedBody
from ...models.estimate_seo_data_feed_source import EstimateSeoDataFeedSource
from ...models.seo_data_estimate import SeoDataEstimate
from ...types import Response


def _get_kwargs(
    source: EstimateSeoDataFeedSource,
    *,
    body: EstimateSeoDataFeedBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/data-sources/{source}/estimate".format(
            source=quote(str(source), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoDataEstimate | None:
    if response.status_code == 200:
        response_200 = SeoDataEstimate.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoDataEstimate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    source: EstimateSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
    body: EstimateSeoDataFeedBody,
) -> Response[Error | SeoDataEstimate]:
    """What a schedule will spend, before it is saved.

     Units per check and per month in the vendor's own unit (API units, rows, credits, domains), for this
    site and its competitors, beside the units the vendor last reported left; for Zinn® Authority, the
    Zinn® credit per check and per month at the price row. Free; spends nothing. Needs `seo.read`.

    Args:
        source (EstimateSeoDataFeedSource):
        body (EstimateSeoDataFeedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDataEstimate]
    """

    kwargs = _get_kwargs(
        source=source,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    source: EstimateSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
    body: EstimateSeoDataFeedBody,
) -> Error | SeoDataEstimate | None:
    """What a schedule will spend, before it is saved.

     Units per check and per month in the vendor's own unit (API units, rows, credits, domains), for this
    site and its competitors, beside the units the vendor last reported left; for Zinn® Authority, the
    Zinn® credit per check and per month at the price row. Free; spends nothing. Needs `seo.read`.

    Args:
        source (EstimateSeoDataFeedSource):
        body (EstimateSeoDataFeedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDataEstimate
    """

    return sync_detailed(
        source=source,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    source: EstimateSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
    body: EstimateSeoDataFeedBody,
) -> Response[Error | SeoDataEstimate]:
    """What a schedule will spend, before it is saved.

     Units per check and per month in the vendor's own unit (API units, rows, credits, domains), for this
    site and its competitors, beside the units the vendor last reported left; for Zinn® Authority, the
    Zinn® credit per check and per month at the price row. Free; spends nothing. Needs `seo.read`.

    Args:
        source (EstimateSeoDataFeedSource):
        body (EstimateSeoDataFeedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDataEstimate]
    """

    kwargs = _get_kwargs(
        source=source,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    source: EstimateSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
    body: EstimateSeoDataFeedBody,
) -> Error | SeoDataEstimate | None:
    """What a schedule will spend, before it is saved.

     Units per check and per month in the vendor's own unit (API units, rows, credits, domains), for this
    site and its competitors, beside the units the vendor last reported left; for Zinn® Authority, the
    Zinn® credit per check and per month at the price row. Free; spends nothing. Needs `seo.read`.

    Args:
        source (EstimateSeoDataFeedSource):
        body (EstimateSeoDataFeedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDataEstimate
    """

    return (
        await asyncio_detailed(
            source=source,
            client=client,
            body=body,
        )
    ).parsed
