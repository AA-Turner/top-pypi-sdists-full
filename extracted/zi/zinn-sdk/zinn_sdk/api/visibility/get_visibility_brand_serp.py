from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_serp_page import BrandSerpPage
from ...models.error import Error
from ...models.get_visibility_brand_serp_sentiment import GetVisibilityBrandSerpSentiment
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    *,
    sentiment: GetVisibilityBrandSerpSentiment | Unset = UNSET,
    history: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_sentiment: str | Unset = UNSET
    if not isinstance(sentiment, Unset):
        json_sentiment = sentiment.value

    params["sentiment"] = json_sentiment

    params["history"] = history

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/brand-serp".format(
            target_id=quote(str(target_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BrandSerpPage | Error | None:
    if response.status_code == 200:
        response_200 = BrandSerpPage.from_dict(response.json())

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
) -> Response[BrandSerpPage | Error]:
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
    sentiment: GetVisibilityBrandSerpSentiment | Unset = UNSET,
    history: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[BrandSerpPage | Error]:
    """Brand page 1 — what Google's first page shows for this brand, with each result's tone.

     The results seen on the latest check of each brand search (or, with `history=true`, every result
    ever seen, newest first), each read as negative, neutral or positive, and the quote for one check
    and for a month of checks, read from the live per-check Zinn® credit price. Never calls the data
    provider. Readable before brand page 1 is switched on (`enabled` false), so the price is seen before
    any check is paid for.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        sentiment (GetVisibilityBrandSerpSentiment | Unset):
        history (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandSerpPage | Error]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        sentiment=sentiment,
        history=history,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    sentiment: GetVisibilityBrandSerpSentiment | Unset = UNSET,
    history: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> BrandSerpPage | Error | None:
    """Brand page 1 — what Google's first page shows for this brand, with each result's tone.

     The results seen on the latest check of each brand search (or, with `history=true`, every result
    ever seen, newest first), each read as negative, neutral or positive, and the quote for one check
    and for a month of checks, read from the live per-check Zinn® credit price. Never calls the data
    provider. Readable before brand page 1 is switched on (`enabled` false), so the price is seen before
    any check is paid for.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        sentiment (GetVisibilityBrandSerpSentiment | Unset):
        history (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandSerpPage | Error
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        sentiment=sentiment,
        history=history,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    sentiment: GetVisibilityBrandSerpSentiment | Unset = UNSET,
    history: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[BrandSerpPage | Error]:
    """Brand page 1 — what Google's first page shows for this brand, with each result's tone.

     The results seen on the latest check of each brand search (or, with `history=true`, every result
    ever seen, newest first), each read as negative, neutral or positive, and the quote for one check
    and for a month of checks, read from the live per-check Zinn® credit price. Never calls the data
    provider. Readable before brand page 1 is switched on (`enabled` false), so the price is seen before
    any check is paid for.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        sentiment (GetVisibilityBrandSerpSentiment | Unset):
        history (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandSerpPage | Error]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        sentiment=sentiment,
        history=history,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    sentiment: GetVisibilityBrandSerpSentiment | Unset = UNSET,
    history: bool | Unset = False,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> BrandSerpPage | Error | None:
    """Brand page 1 — what Google's first page shows for this brand, with each result's tone.

     The results seen on the latest check of each brand search (or, with `history=true`, every result
    ever seen, newest first), each read as negative, neutral or positive, and the quote for one check
    and for a month of checks, read from the live per-check Zinn® credit price. Never calls the data
    provider. Readable before brand page 1 is switched on (`enabled` false), so the price is seen before
    any check is paid for.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        sentiment (GetVisibilityBrandSerpSentiment | Unset):
        history (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandSerpPage | Error
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            sentiment=sentiment,
            history=history,
            limit=limit,
            offset=offset,
        )
    ).parsed
