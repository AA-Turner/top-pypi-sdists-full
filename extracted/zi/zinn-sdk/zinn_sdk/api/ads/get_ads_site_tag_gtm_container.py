from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_site_tag_gtm_container_response_200 import GetAdsSiteTagGtmContainerResponse200
from ...types import Response


def _get_kwargs(
    tag_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/site-tags/{tag_id}/gtm-container".format(
            tag_id=quote(str(tag_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsSiteTagGtmContainerResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsSiteTagGtmContainerResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsSiteTagGtmContainerResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsSiteTagGtmContainerResponse200]:
    """The Google Tag Manager container to import, built from the same site tag.

     Gated on `ads.view` (docs/1006 §84). A GTM export (format 2) the customer imports in Admin → Import
    container (choose Merge): consent defaults on Consent Initialization, the Conversion Linker and
    Google tag, one Google Ads conversion tag per label (fired by the data-layer event `zinn_<kind>`),
    Microsoft UET and the Meta pixel (the Meta tags require `ad_storage` consent). The site pushes
    `{event: "zinn_purchase", zinn: {value_minor, currency, transaction_id}}`.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsSiteTagGtmContainerResponse200]
    """

    kwargs = _get_kwargs(
        tag_id=tag_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsSiteTagGtmContainerResponse200 | None:
    """The Google Tag Manager container to import, built from the same site tag.

     Gated on `ads.view` (docs/1006 §84). A GTM export (format 2) the customer imports in Admin → Import
    container (choose Merge): consent defaults on Consent Initialization, the Conversion Linker and
    Google tag, one Google Ads conversion tag per label (fired by the data-layer event `zinn_<kind>`),
    Microsoft UET and the Meta pixel (the Meta tags require `ad_storage` consent). The site pushes
    `{event: "zinn_purchase", zinn: {value_minor, currency, transaction_id}}`.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsSiteTagGtmContainerResponse200
    """

    return sync_detailed(
        tag_id=tag_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsSiteTagGtmContainerResponse200]:
    """The Google Tag Manager container to import, built from the same site tag.

     Gated on `ads.view` (docs/1006 §84). A GTM export (format 2) the customer imports in Admin → Import
    container (choose Merge): consent defaults on Consent Initialization, the Conversion Linker and
    Google tag, one Google Ads conversion tag per label (fired by the data-layer event `zinn_<kind>`),
    Microsoft UET and the Meta pixel (the Meta tags require `ad_storage` consent). The site pushes
    `{event: "zinn_purchase", zinn: {value_minor, currency, transaction_id}}`.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsSiteTagGtmContainerResponse200]
    """

    kwargs = _get_kwargs(
        tag_id=tag_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsSiteTagGtmContainerResponse200 | None:
    """The Google Tag Manager container to import, built from the same site tag.

     Gated on `ads.view` (docs/1006 §84). A GTM export (format 2) the customer imports in Admin → Import
    container (choose Merge): consent defaults on Consent Initialization, the Conversion Linker and
    Google tag, one Google Ads conversion tag per label (fired by the data-layer event `zinn_<kind>`),
    Microsoft UET and the Meta pixel (the Meta tags require `ad_storage` consent). The site pushes
    `{event: "zinn_purchase", zinn: {value_minor, currency, transaction_id}}`.

    Args:
        tag_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsSiteTagGtmContainerResponse200
    """

    return (
        await asyncio_detailed(
            tag_id=tag_id,
            client=client,
        )
    ).parsed
