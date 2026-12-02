from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_build_image_quote_envelope import SiteBuildImageQuoteEnvelope
from ...types import Response


def _get_kwargs(
    site_build_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/site-builds/{site_build_id}/images".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBuildImageQuoteEnvelope | None:
    if response.status_code == 200:
        response_200 = SiteBuildImageQuoteEnvelope.from_dict(response.json())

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
) -> Response[Error | SiteBuildImageQuoteEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteBuildImageQuoteEnvelope]:
    """What generating this draft's images would cost. Spends nothing.

     Lists every image the generated markup asks for and prices them, **without generating anything and
    without charging anything**. Images already generated for this draft are listed separately and are
    not quoted again.

    The list comes from the `<img>` tags in the generated HTML rather than from a number anybody types,
    so the count shown is the number of images the site actually uses.

    `unit_price_usd_micros` is `0` when the organization is on its own provider key — that is the true
    answer to "what will we charge you", not a missing value; their own provider bills them directly.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildImageQuoteEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteBuildImageQuoteEnvelope | None:
    """What generating this draft's images would cost. Spends nothing.

     Lists every image the generated markup asks for and prices them, **without generating anything and
    without charging anything**. Images already generated for this draft are listed separately and are
    not quoted again.

    The list comes from the `<img>` tags in the generated HTML rather than from a number anybody types,
    so the count shown is the number of images the site actually uses.

    `unit_price_usd_micros` is `0` when the organization is on its own provider key — that is the true
    answer to "what will we charge you", not a missing value; their own provider bills them directly.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildImageQuoteEnvelope
    """

    return sync_detailed(
        site_build_id=site_build_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteBuildImageQuoteEnvelope]:
    """What generating this draft's images would cost. Spends nothing.

     Lists every image the generated markup asks for and prices them, **without generating anything and
    without charging anything**. Images already generated for this draft are listed separately and are
    not quoted again.

    The list comes from the `<img>` tags in the generated HTML rather than from a number anybody types,
    so the count shown is the number of images the site actually uses.

    `unit_price_usd_micros` is `0` when the organization is on its own provider key — that is the true
    answer to "what will we charge you", not a missing value; their own provider bills them directly.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildImageQuoteEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteBuildImageQuoteEnvelope | None:
    """What generating this draft's images would cost. Spends nothing.

     Lists every image the generated markup asks for and prices them, **without generating anything and
    without charging anything**. Images already generated for this draft are listed separately and are
    not quoted again.

    The list comes from the `<img>` tags in the generated HTML rather than from a number anybody types,
    so the count shown is the number of images the site actually uses.

    `unit_price_usd_micros` is `0` when the organization is on its own provider key — that is the true
    answer to "what will we charge you", not a missing value; their own provider bills them directly.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildImageQuoteEnvelope
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
        )
    ).parsed
